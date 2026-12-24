using System;
using System.Collections.Generic;
using System.Globalization;
using Softing.OPCToolbox;
using Softing.OPCToolbox.Server;

namespace CoreMiner.OpcDa
{
    internal sealed class PlantCreator : Creator
    {
        public override DaAddressSpaceRoot CreateDaAddressSpaceRoot() { return new PlantRoot(); }
        public override DaAddressSpaceElement CreateInternalDaAddressSpaceElement(
            string itemId, string name, uint userData, uint objectHandle, uint parentHandle)
        {
            return new PlantElement(itemId, name, userData, objectHandle, parentHandle);
        }
        public override DaTransaction CreateTransaction(EnumTransactionType type, DaRequest[] requests, uint session)
        {
            return new PlantTransaction(type, requests, session);
        }
        public override DaRequest CreateRequest(EnumTransactionType type, uint session,
            DaAddressSpaceElement element, int propertyId, uint requestHandle)
        {
            return new DaRequest(type, session, element, propertyId, requestHandle);
        }
    }

    /// <summary>ItemIDs fora da árvore são rejeitados (OPC_E_UNKNOWNITEMID), nunca criados dinamicamente.</summary>
    internal sealed class PlantRoot : DaAddressSpaceRoot
    {
        public override int QueryAddressSpaceElementData(string elementId, out AddressSpaceElement element)
        {
            element = null;
            return (int)EnumResultCode.E_UNKNOWNITEMID;
        }
    }

    internal sealed class PlantElement : DaAddressSpaceElement
    {
        public PlantElement() { }
        public PlantElement(string itemId, string name, uint userData, uint objectHandle, uint parentHandle)
            : base(itemId, name, userData, objectHandle, parentHandle) { }
        public bool Writable;
    }

    internal sealed class PlantTransaction : DaTransaction
    {
        public PlantTransaction(EnumTransactionType type, DaRequest[] requests, uint session)
            : base(type, requests, session) { }

        public override int HandleReadRequests()
        {
            foreach (DaRequest request in Requests)
            {
                if (request == null || !request.ProgressRequestState(EnumRequestState.CREATED, EnumRequestState.INPROGRESS)) continue;
                ValueQT cached = null;
                request.AddressSpaceElement.GetCacheValue(ref cached);
                request.Value = cached;
                request.Result = EnumResultCode.S_OK;
            }
            return CompleteRequests();
        }

        public override int HandleWriteRequests()
        {
            foreach (DaRequest request in Requests)
            {
                if (request == null || !request.ProgressRequestState(EnumRequestState.CREATED, EnumRequestState.INPROGRESS)) continue;
                request.Result = PlantNamespace.Write((PlantElement)request.AddressSpaceElement, request.Value);
            }
            return CompleteRequests();
        }
    }

    internal sealed class PlantNamespace
    {
        private static PlantBridge _bridge;
        private static PlantNamespace _instance;
        private readonly object _gate = new object();
        private readonly Dictionary<string, PlantElement> _elements = new Dictionary<string, PlantElement>();
        private readonly Dictionary<string, string> _last = new Dictionary<string, string>();
        private readonly Application _app;
        private long _revision = -1;

        private PlantNamespace(Application app) { _app = app; }

        public static PlantNamespace Build(Application app, SnapshotData snapshot)
        {
            _bridge = PlantBridge.Connect();
            var ns = new PlantNamespace(app);
            var nodes = new Dictionary<string, DaAddressSpaceElement>();
            foreach (TagRow tag in snapshot.Tags)
            {
                string[] parts = tag.Id.Split('.');
                DaAddressSpaceElement parent = null; // null = raiz do espaço de endereços
                string path = "";
                for (int i = 0; i < parts.Length - 1; i++)
                {
                    path = path.Length == 0 ? parts[i] : path + "." + parts[i];
                    DaAddressSpaceElement node;
                    if (!nodes.TryGetValue(path, out node))
                    {
                        node = new PlantElement { Name = parts[i], HasChildren = true, IoMode = EnumIoMode.NONE };
                        if (!AddChild(app, parent, node)) throw new InvalidOperationException("nó duplicado: " + path);
                        nodes[path] = node;
                    }
                    parent = node;
                }
                var leaf = new PlantElement
                {
                    Name = parts[parts.Length - 1],
                    AccessRights = tag.Writable ? EnumAccessRights.READWRITEABLE : EnumAccessRights.READABLE,
                    Datatype = typeof(double),
                    IoMode = EnumIoMode.REPORT,
                    Writable = tag.Writable,
                };
                if (!AddChild(app, parent, leaf)) throw new InvalidOperationException("tag duplicada: " + tag.Id);
                if (tag.Low.HasValue && tag.High.HasValue) leaf.SetEUInfoAnalog(tag.Low.Value, tag.High.Value);
                ns._elements[tag.Id] = leaf;
            }
            _instance = ns;
            ns.Publish(snapshot);
            return ns;
        }

        private static bool AddChild(Application app, DaAddressSpaceElement parent, DaAddressSpaceElement child)
        {
            return parent == null ? app.DaAddressSpaceRoot.AddChild(child) : parent.AddChild(child);
        }

        private static EnumQuality QualityOf(TagRow row, string error)
        {
            if (row.Quality == "Good" && row.Value.HasValue) return EnumQuality.GOOD;
            return error != null ? EnumQuality.BAD_DEVICE_FAILURE : EnumQuality.BAD_SENSOR_FAILURE;
        }

        public void Publish(SnapshotData snapshot)
        {
            lock (_gate) PublishLocked(snapshot);
        }

        private void PublishLocked(SnapshotData snapshot)
        {
            if (snapshot.Revision == _revision) return;
            _revision = snapshot.Revision;
            var elements = new List<DaAddressSpaceElement>();
            var values = new List<ValueQT>();
            foreach (TagRow row in snapshot.Tags)
            {
                PlantElement element;
                if (!_elements.TryGetValue(row.Id, out element)) continue;
                EnumQuality quality = QualityOf(row, snapshot.Error);
                string key = (row.Value.HasValue ? row.Value.Value.ToString("R", CultureInfo.InvariantCulture) : "null") + "|" + quality + "|" + row.Timestamp;
                string previous;
                if (_last.TryGetValue(row.Id, out previous) && previous == key) continue;
                _last[row.Id] = key;
                DateTime stamp;
                if (!DateTime.TryParse(row.Timestamp, CultureInfo.InvariantCulture,
                        DateTimeStyles.AdjustToUniversal | DateTimeStyles.AssumeUniversal, out stamp)) stamp = DateTime.UtcNow;
                elements.Add(element);
                values.Add(new ValueQT(row.Value.HasValue ? (object)row.Value.Value : (object)0.0, quality, stamp));
            }
            if (elements.Count > 0) _app.DaAddressSpaceRoot.ValuesChanged(elements.ToArray(), values.ToArray());
        }

        public void MarkAllBad(EnumQuality quality)
        {
            lock (_gate) MarkAllBadLocked(quality);
        }

        private void MarkAllBadLocked(EnumQuality quality)
        {
            var elements = new List<DaAddressSpaceElement>();
            var values = new List<ValueQT>();
            foreach (KeyValuePair<string, PlantElement> kv in _elements)
            {
                elements.Add(kv.Value);
                values.Add(new ValueQT(0.0, quality, DateTime.UtcNow));
            }
            _last.Clear();
            _revision = -1;
            if (elements.Count > 0) _app.DaAddressSpaceRoot.ValuesChanged(elements.ToArray(), values.ToArray());
        }

        public static EnumResultCode Write(PlantElement element, ValueQT value)
        {
            if (element == null || !element.Writable) return EnumResultCode.E_BADRIGHTS;
            double number;
            try
            {
                if (value == null || value.Data == null || value.Data is bool || value.Data is string) return EnumResultCode.E_BADTYPE;
                number = Convert.ToDouble(value.Data, CultureInfo.InvariantCulture);
            }
            catch (Exception) { return EnumResultCode.E_BADTYPE; }
            if (double.IsNaN(number) || double.IsInfinity(number)) return EnumResultCode.E_RANGE;
            try
            {
                WriteOutcome outcome = _bridge.Write(element.ItemId, number);
                if (outcome.Ok)
                {
                    // leitura imediata após a escrita deve ver o novo valor (sem esperar o ciclo de 100 ms)
                    // falha na publicação NÃO desfaz a escrita aplicada: o próximo ciclo republica
                    try { if (_instance != null) _instance.Publish(_bridge.Snapshot()); }
                    catch (Exception) { }
                    return EnumResultCode.S_OK;
                }
                if (outcome.Status == 403) return EnumResultCode.E_BADRIGHTS;
                return outcome.Code == "type" ? EnumResultCode.E_BADTYPE
                     : outcome.Code == "fault" ? EnumResultCode.E_FAIL
                     : EnumResultCode.E_RANGE;
            }
            catch (Exception) { return EnumResultCode.E_FAIL; }
        }
    }
}
