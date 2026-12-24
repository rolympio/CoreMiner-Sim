using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Text;
using System.Web.Script.Serialization;

namespace CoreMiner.OpcDa
{
    /// <summary>Linha de tag do snapshot do runtime (contrato IPC v1).</summary>
    internal sealed class TagRow
    {
        public string Id, Unit, Quality, Timestamp;
        public bool Writable;
        public double? Low, High, Value;
    }

    internal sealed class SnapshotData
    {
        public long Revision;
        public string Error;
        public List<TagRow> Tags = new List<TagRow>();
    }

    internal sealed class WriteOutcome
    {
        public int Status;
        public string Code;
        public bool Ok { get { return Status == 200; } }
    }

    /// <summary>Cliente do IPC local (loopback + Bearer). Nunca registra o token.</summary>
    internal sealed class PlantBridge
    {
        private const int Contract = 1;
        private readonly string _url, _token;
        private static readonly JavaScriptSerializer Json = new JavaScriptSerializer { MaxJsonLength = int.MaxValue };

        private PlantBridge(string url, string token) { _url = url.TrimEnd('/'); _token = token; }

        public static PlantBridge Connect()
        {
            string url = Environment.GetEnvironmentVariable("COREMINER_IPC_URL");
            string token = Environment.GetEnvironmentVariable("COREMINER_IPC_TOKEN");
            if (string.IsNullOrEmpty(url) || string.IsNullOrEmpty(token))
            {
                // Ativação COM por um cliente DA: descobre a sessão pelo arquivo do usuário atual.
                string path = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                    "CoreMiner", "VirtualPlant", "ipc.json");
                if (!File.Exists(path)) throw new InvalidOperationException("nenhuma sessão ativa (inicie a Planta Virtual)");
                var doc = (Dictionary<string, object>)Json.DeserializeObject(File.ReadAllText(path, Encoding.UTF8));
                url = (string)doc["url"];
                token = (string)doc["token"];
                // arquivo obsoleto (sessão que caiu): o processo dono precisa estar vivo
                int pid = Convert.ToInt32(doc["pid"]);
                try { System.Diagnostics.Process.GetProcessById(pid); }
                catch (ArgumentException) { throw new InvalidOperationException("sessão obsoleta (processo " + pid + " não existe)"); }
            }
            var bridge = new PlantBridge(url, token);
            bridge.Snapshot(); // falha cedo e de forma explícita se o runtime não responde
            return bridge;
        }

        private HttpWebRequest Request(string path, string method)
        {
            var req = (HttpWebRequest)WebRequest.Create(_url + path);
            req.Method = method;
            req.Timeout = 3000;
            req.ReadWriteTimeout = 3000;
            req.Proxy = null; // loopback: nunca via proxy
            req.Headers["Authorization"] = "Bearer " + _token;
            return req;
        }

        private static string Body(WebResponse response)
        {
            using (var reader = new StreamReader(response.GetResponseStream(), Encoding.UTF8)) return reader.ReadToEnd();
        }

        public SnapshotData Snapshot()
        {
            using (WebResponse response = Request("/v1/snapshot", "GET").GetResponse())
            {
                var doc = (Dictionary<string, object>)Json.DeserializeObject(Body(response));
                if (Convert.ToInt32(doc["contract"]) != Contract)
                    throw new InvalidOperationException("versão de contrato IPC incompatível");
                var data = new SnapshotData { Revision = Convert.ToInt64(doc["revision"]), Error = doc["error"] as string };
                foreach (Dictionary<string, object> row in (IEnumerable)doc["tags"])
                {
                    data.Tags.Add(new TagRow
                    {
                        Id = (string)row["id"],
                        Unit = row["unit"] as string ?? "",
                        Writable = (bool)row["writable"],
                        Low = row["low"] == null ? (double?)null : Convert.ToDouble(row["low"]),
                        High = row["high"] == null ? (double?)null : Convert.ToDouble(row["high"]),
                        Value = row["value"] == null ? (double?)null : Convert.ToDouble(row["value"]),
                        Quality = (string)row["quality"],
                        Timestamp = row["timestamp"] as string ?? "",
                    });
                }
                return data;
            }
        }

        public WriteOutcome Write(string id, double value)
        {
            HttpWebRequest req = Request("/v1/write", "POST");
            byte[] payload = Encoding.UTF8.GetBytes(Json.Serialize(new Dictionary<string, object> { { "id", id }, { "value", value } }));
            req.ContentType = "application/json";
            req.ContentLength = payload.Length;
            using (Stream stream = req.GetRequestStream()) stream.Write(payload, 0, payload.Length);
            try
            {
                using (req.GetResponse()) return new WriteOutcome { Status = 200 };
            }
            catch (WebException exc)
            {
                var response = exc.Response as HttpWebResponse;
                if (response == null) throw;
                var doc = (Dictionary<string, object>)Json.DeserializeObject(Body(response));
                return new WriteOutcome { Status = (int)response.StatusCode, Code = doc.ContainsKey("code") ? (string)doc["code"] : "invalid" };
            }
        }
    }
}
