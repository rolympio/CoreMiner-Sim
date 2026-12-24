// CoreMiner.OpcDa: servidor OPC DA Classic NATIVO (COM out-of-process) da Planta Virtual.
// Lê/escreve a mesma fonte de verdade do runtime por IPC local autenticado; jamais consulta o UA.
// Código original; usa a API do Softing OPC Classic SDK (MIT, ver THIRD_PARTY_NOTICES_VIRTUAL_PLANT.md).
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Security.AccessControl;
using System.Security.Principal;
using System.Threading;
using Softing.OPCToolbox;
using Softing.OPCToolbox.Server;

namespace CoreMiner.OpcDa
{
    internal static class Identity
    {
        public const string Clsid = "{BAFB31E8-AAEC-4392-8D10-04F574CC55A3}";
        public const string ProgId = "CoreMiner.VirtualPlant.DA.1";
        public const string VerIndProgId = "CoreMiner.VirtualPlant.DA";
        public const string Description = "CoreMiner Virtual Plant OPC DA Server (PLANTA VIRTUAL / SIMULADO)";
    }

    internal static class Program
    {
        private static readonly ManualResetEvent Stopped = new ManualResetEvent(false);

        private static int Main(string[] args)
        {
            Console.OutputEncoding = System.Text.Encoding.UTF8;
            Application app = Application.Instance;
            app.VersionOtb = 447;
            app.AppType = EnumApplicationType.EXECUTABLE;
            app.ClsidDa = Identity.Clsid;
            app.ProgIdDa = Identity.ProgId;
            app.VerIndProgIdDa = Identity.VerIndProgId;
            app.Description = Identity.Description;
            app.ServiceName = string.Empty;
            app.IpPortHTTP = 0; // sem servidor HTTP/XML-DA: somente COM
            app.MajorVersion = 1;
            app.MinorVersion = 0;
            app.PatchVersion = 0;
            app.BuildNumber = 0;
            app.VendorInfo = "CoreMiner";
            app.MinUpdateRateDa = 100;
            app.ClientCheckPeriod = 30000;
            app.AddressSpaceDelimiter = '.'; // igual ao delimitador dos IDs de tag do runtime
            app.PropertyDelimiter = '#';
            app.ShutdownRequest += delegate { Stopped.Set(); return 0; };
            // DCOM: padrões do toolkit (auth CONNECT, imp IDENTIFY) sobre os padrões de MÁQUINA do Windows.
            // O produto NÃO endurece nem relaxa o DCOM; acesso remoto depende da configuração da máquina (ver ADR-004).

            var creator = new PlantCreator();
            int result = app.Initialize(creator);
            if (!ResultCode.SUCCEEDED(result))
            {
                Console.Error.WriteLine("Falha ao inicializar o toolkit OPC: 0x" + result.ToString("X8"));
                return 2;
            }

            // -RegServer / -UnregServer / -Embedding; S_FALSE = operação de registro concluída
            result = app.ProcessCommandLine(Environment.CommandLine);
            if (result != (int)EnumResultCode.S_OK)
            {
                bool done = result == (int)EnumResultCode.S_FALSE;
                app.Terminate();
                return done ? 0 : 3;
            }

            PlantBridge bridge;
            try
            {
                bridge = PlantBridge.Connect();
            }
            catch (Exception exc)
            {
                Console.Error.WriteLine("Sessão da planta virtual indisponível: " + exc.Message);
                app.Terminate();
                return 4;
            }

            if (!ResultCode.SUCCEEDED(app.Start()))
            {
                Console.Error.WriteLine("Falha ao iniciar o servidor DA");
                app.Terminate();
                return 5;
            }

            PlantNamespace ns = PlantNamespace.Build(app, bridge.Snapshot());
            app.Ready();
            Console.WriteLine("COREMINER_DA_READY");
            Console.Out.Flush();

            DateTime? downSince = null;
            while (!Stopped.WaitOne(100))
            {
                try
                {
                    ns.Publish(bridge.Snapshot());
                    downSince = null;
                }
                catch (Exception)
                {
                    // IPC indisponível: tags viram BAD_NOT_CONNECTED; sessão encerrada por mais de 3 s => sai
                    ns.MarkAllBad(EnumQuality.BAD_NOT_CONNECTED);
                    if (downSince == null) downSince = DateTime.UtcNow;
                    else if ((DateTime.UtcNow - downSince.Value).TotalSeconds >= 3) break;
                }
            }

            app.Stop();
            app.Terminate();
            return 0;
        }
    }
}
