// Cliente OPC DA independente: usa os RCWs da OPC Foundation (OpcComRcw, MIT) direto sobre
// IOPCServer/IOPCItemMgt/IOPCSyncIO/IOPCBrowseServerAddressSpace/IOPCDataCallback.
// Não usa nada do Softing SDK, portanto valida o servidor do CoreMiner contra a especificação.
// Uso:  TestClient.exe scenario | read <tag> | write <tag> <valor>      (ProgID por COREMINER_DA_PROGID)
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Runtime.InteropServices;
using System.Threading;
using OpcRcw.Comn;
using OpcRcw.Da;
using FILETIME = OpcRcw.Da.FILETIME;

namespace CoreMiner.OpcDa.TestClient
{
    internal sealed class Callback : IOPCDataCallback
    {
        public readonly List<string> Changes = new List<string>();
        public void OnDataChange(int t, int g, int mq, int me, int count, int[] h, object[] v, short[] q, FILETIME[] ts, int[] e)
        {
            lock (Changes)
                for (int i = 0; i < count; i++)
                    Changes.Add(h[i] + "|" + Convert.ToString(v[i], CultureInfo.InvariantCulture) + "|" + q[i]);
        }
        public void OnReadComplete(int t, int g, int mq, int me, int c, int[] h, object[] v, short[] q, FILETIME[] ts, int[] e) { }
        public void OnWriteComplete(int t, int g, int me, int c, int[] h, int[] e) { }
        public void OnCancelComplete(int t, int g) { }
    }

    internal static class Program
    {
        private const string SP = "Feed.misturador.first.Solids.SP";
        private const string ACT = "Feed.misturador.first.Solids.ACT";
        private const string PV = "Stream.ciclone.overflow.solids_tph.PV";
        private static int _failed, _total;

        private static void Check(string name, bool ok, string detail = "")
        {
            _total++;
            if (!ok) _failed++;
            Console.WriteLine((ok ? "PASS " : "FAIL ") + name + (detail.Length > 0 ? " " + detail : ""));
        }

        private static object CreateServer()
        {
            string progId = Environment.GetEnvironmentVariable("COREMINER_DA_PROGID") ?? "CoreMiner.VirtualPlant.DA.1";
            Type type = Type.GetTypeFromProgID(progId, true);
            return Activator.CreateInstance(type);
        }

        private sealed class Group
        {
            public IOPCItemMgt Items; public IOPCSyncIO Sync; public int Handle; public object Raw;
            public Callback Callback; public int Server;
        }

        private static Group AddGroup(IOPCServer server, int rate, bool withCallback)
        {
            var g = new Group();
            Guid iid = typeof(IOPCItemMgt).GUID;
            server.AddGroup("g" + Guid.NewGuid().ToString("N"), 1, rate, 1, IntPtr.Zero, IntPtr.Zero, 0x409,
                out g.Server, out int revised, ref iid, out g.Raw);
            g.Items = (IOPCItemMgt)g.Raw;
            g.Sync = (IOPCSyncIO)g.Raw;
            if (withCallback)
            {
                g.Callback = new Callback();
                var container = (System.Runtime.InteropServices.ComTypes.IConnectionPointContainer)g.Raw;
                Guid cb = typeof(IOPCDataCallback).GUID;
                container.FindConnectionPoint(ref cb, out System.Runtime.InteropServices.ComTypes.IConnectionPoint point);
                point.Advise(g.Callback, out int cookie);
            }
            return g;
        }

        private static int[] AddItems(Group g, string[] ids, out int[] errors)
        {
            var defs = new OPCITEMDEF[ids.Length];
            for (int i = 0; i < ids.Length; i++)
                defs[i] = new OPCITEMDEF { szItemID = ids[i], szAccessPath = "", bActive = 1, hClient = 100 + i, vtRequestedDataType = (short)VarEnum.VT_R8 };
            g.Items.AddItems(ids.Length, defs, out IntPtr results, out IntPtr errs);
            errors = ReadInts(errs, ids.Length);
            var handles = new int[ids.Length];
            int size = Marshal.SizeOf(typeof(OPCITEMRESULT));
            for (int i = 0; i < ids.Length; i++)
                if (errors[i] >= 0)
                    handles[i] = ((OPCITEMRESULT)Marshal.PtrToStructure(IntPtr.Add(results, i * size), typeof(OPCITEMRESULT))).hServer;
            Marshal.FreeCoTaskMem(results);
            Marshal.FreeCoTaskMem(errs);
            return handles;
        }

        private static int[] ReadInts(IntPtr ptr, int n)
        {
            var arr = new int[n];
            if (ptr != IntPtr.Zero) Marshal.Copy(ptr, arr, 0, n);
            return arr;
        }

        private struct Reading { public double Value; public int Quality; public DateTime Stamp; public int Error; }

        private static Reading[] Read(Group g, int[] handles)
        {
            g.Sync.Read(OPCDATASOURCE.OPC_DS_DEVICE, handles.Length, handles, out IntPtr values, out IntPtr errs);
            int[] errors = ReadInts(errs, handles.Length);
            var res = new Reading[handles.Length];
            int size = Marshal.SizeOf(typeof(OPCITEMSTATE));
            for (int i = 0; i < handles.Length; i++)
            {
                var state = (OPCITEMSTATE)Marshal.PtrToStructure(IntPtr.Add(values, i * size), typeof(OPCITEMSTATE));
                long ft = ((long)state.ftTimeStamp.dwHighDateTime << 32) | (uint)state.ftTimeStamp.dwLowDateTime;
                res[i] = new Reading
                {
                    Error = errors[i], Quality = state.wQuality,
                    Value = state.vDataValue is double ? (double)state.vDataValue : double.NaN,
                    Stamp = ft > 0 ? DateTime.FromFileTimeUtc(ft) : DateTime.MinValue,
                };
            }
            Marshal.FreeCoTaskMem(values);
            Marshal.FreeCoTaskMem(errs);
            return res;
        }

        private static int WriteOne(Group g, int handle, object value)
        {
            g.Sync.Write(1, new[] { handle }, new[] { value }, out IntPtr errs);
            int error = ReadInts(errs, 1)[0];
            Marshal.FreeCoTaskMem(errs);
            return error;
        }

        private static List<string> BrowseAll(IOPCBrowseServerAddressSpace browse, int depth)
        {
            var found = new List<string>();
            if (depth > 8) return found;
            foreach (string leaf in List(browse, OPCBROWSETYPE.OPC_LEAF)) found.Add(leaf);
            foreach (string branch in List(browse, OPCBROWSETYPE.OPC_BRANCH))
            {
                browse.ChangeBrowsePosition(OPCBROWSEDIRECTION.OPC_BROWSE_DOWN, branch);
                found.AddRange(BrowseAll(browse, depth + 1));
                browse.ChangeBrowsePosition(OPCBROWSEDIRECTION.OPC_BROWSE_UP, "");
            }
            return found;
        }

        private static List<string> List(IOPCBrowseServerAddressSpace browse, OPCBROWSETYPE type)
        {
            var list = new List<string>();
            browse.BrowseOPCItemIDs(type, "", 0, 0, out IEnumString enumerator);
            const int batch = 16;
            IntPtr buffer = Marshal.AllocCoTaskMem(batch * IntPtr.Size);
            try
            {
                while (true)
                {
                    enumerator.RemoteNext(batch, buffer, out int fetched);
                    for (int i = 0; i < fetched; i++)
                    {
                        IntPtr item = Marshal.ReadIntPtr(buffer, i * IntPtr.Size);
                        list.Add(Marshal.PtrToStringUni(item));
                        Marshal.FreeCoTaskMem(item);
                    }
                    if (fetched == 0) break;
                }
            }
            finally { Marshal.FreeCoTaskMem(buffer); }
            return list;
        }
        private static int Scenario()
        {
            object raw = CreateServer();
            var server = (IOPCServer)raw;
            var browse = (IOPCBrowseServerAddressSpace)raw;

            browse.QueryOrganization(out OPCNAMESPACETYPE org);
            Check("namespace hierárquico", org == OPCNAMESPACETYPE.OPC_NS_HIERARCHIAL);
            browse.ChangeBrowsePosition(OPCBROWSEDIRECTION.OPC_BROWSE_TO, "");
            List<string> leaves = BrowseAll(browse, 0);
            Check("browse encontra tags (nomes folha)", leaves.Count > 10, leaves.Count + " folhas");
            browse.ChangeBrowsePosition(OPCBROWSEDIRECTION.OPC_BROWSE_TO, "");
            foreach (string level in new[] { "Feed", "misturador", "first", "Solids" })
                browse.ChangeBrowsePosition(OPCBROWSEDIRECTION.OPC_BROWSE_DOWN, level);
            browse.GetItemID("SP", out string fullId);
            Check("GetItemID devolve o ItemID completo", fullId == SP, fullId);
            browse.ChangeBrowsePosition(OPCBROWSEDIRECTION.OPC_BROWSE_TO, "");

            Group g = AddGroup(server, 100, true);
            int[] errors;
            int[] h = AddItems(g, new[] { SP, ACT, PV, "nao.existe.item" }, out errors);
            Check("AddItems tags válidas", errors[0] >= 0 && errors[1] >= 0 && errors[2] >= 0);
            Check("ItemID desconhecido recusado (E_UNKNOWNITEMID)", errors[3] == unchecked((int)0xC0040007), "0x" + errors[3].ToString("X8"));

            WriteOne(g, h[0], 100.0); // estado inicial repetível
            Thread.Sleep(300);
            Reading[] r = Read(g, new[] { h[0], h[1], h[2] });
            Check("leitura SP Good", r[0].Error == 0 && (r[0].Quality & 0xC0) == 0xC0 && Math.Abs(r[0].Value - 100) < 1e-9, r[0].Value + " q=" + r[0].Quality);
            Check("FILETIME UTC plausível", Math.Abs((DateTime.UtcNow - r[0].Stamp).TotalMinutes) < 30, r[0].Stamp.ToString("o"));

            Check("escrita legal SP=130", WriteOne(g, h[0], 130.0) == 0);
            Check("releitura imediata SP=130", Math.Abs(Read(g, new[] { h[0] })[0].Value - 130) < 1e-9);
            Check("escrita em PV (somente leitura) -> E_BADRIGHTS", WriteOne(g, h[2], 1.0) == unchecked((int)0xC0040006));
            Check("escrita fora de faixa -> E_RANGE", WriteOne(g, h[0], 9999.0) == unchecked((int)0xC004000B));
            Check("escrita NaN -> E_RANGE", WriteOne(g, h[0], double.NaN) == unchecked((int)0xC004000B));
            int stringCode = WriteOne(g, h[0], "abc");
            // o toolkit converte o VARIANT antes do handler: DISP_E_TYPEMISMATCH (0x80020005) é equivalente a E_BADTYPE
            Check("escrita string recusada (E_BADTYPE/DISP_E_TYPEMISMATCH)",
                stringCode == unchecked((int)0xC0040004) || stringCode == unchecked((int)0x80020005), "0x" + stringCode.ToString("X8"));
            Check("SP preservado após recusas", Math.Abs(Read(g, new[] { h[0] })[0].Value - 130) < 1e-9);

            // callback (advise): ACT precisa mudar quando o runtime passa a andar
            Thread.Sleep(3500);
            int actChanges;
            lock (g.Callback.Changes) actChanges = g.Callback.Changes.FindAll(c => c.StartsWith("101|")).Count;
            Check("OnDataChange entrega ACT (advise)", actChanges >= 2, actChanges + " notificações");
            server.RemoveGroup(g.Server, 1);
            return _failed == 0 ? 0 : 1;
        }

        private static int Main(string[] args)
        {
            try
            {
                if (args.Length == 0 || args[0] == "scenario")
                {
                    int rc = Scenario();
                    Console.WriteLine("RESUMO " + (_total - _failed) + "/" + _total + " aprovados");
                    return rc;
                }
                object raw = CreateServer();
                Group g = AddGroup((IOPCServer)raw, 100, false);
                int[] errors;
                int[] h = AddItems(g, new[] { args[1] }, out errors);
                if (errors[0] < 0) { Console.WriteLine("ERRO AddItems 0x" + errors[0].ToString("X8")); return 2; }
                if (args[0] == "write")
                {
                    int e = WriteOne(g, h[0], double.Parse(args[2], CultureInfo.InvariantCulture));
                    Console.WriteLine("write=0x" + e.ToString("X8"));
                }
                Reading rd = Read(g, h)[0];
                Console.WriteLine("value=" + rd.Value.ToString("R", CultureInfo.InvariantCulture) + " quality=" + rd.Quality + " ts=" + rd.Stamp.ToString("o"));
                return 0;
            }
            catch (Exception exc)
            {
                Console.WriteLine("EXCECAO " + exc.GetType().Name + ": " + exc.Message);
                return 3;
            }
        }
    }
}
