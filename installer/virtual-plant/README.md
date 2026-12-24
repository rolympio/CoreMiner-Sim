# Instalador MSI da Planta Virtual (OPC UA/DA)

Pacote **adicional** ao instalador Inno Setup do aplicativo (`installer/coreminer.iss`, inalterado). Gerado com
**WiX Toolset 5.0.2** (nunca o 7: exige aceitar o EULA OSMF). **Sem assinatura de código** (decisão/despesa do mantenedor).

## O que instala

| Recurso | Conteúdo |
|---|---|
| Servidor OPC DA + Core Components | `CoreMiner.OpcDa.exe`, `OPCToolboxNET.dll`, `OTBux64.dll` (CRT estático) em `C:\Program Files\CoreMiner\opcda`; merge modules dos **OPC Core Components** x64+x86 (proxy/stub DCOM, OpcEnum) compilados do fonte MIT; scripts `Diagnose-VirtualPlant.ps1` e `Register-DaServer.ps1` |
| Registro COM (opcional) | CLSID `{BAFB31E8-AAEC-4392-8D10-04F574CC55A3}`, ProgID `CoreMiner.VirtualPlant.DA.1`, categorias OPC DA 2.0/3.0 — somente com `REGISTER_COM=1` (padrão) |
| Aplicativo (opcional) | passe `AppDir` ao `build.ps1` para incluir `dist/CoreMinerSim` (PyInstaller) |

## Gerar

```powershell
dotnet tool install --global wix --version 5.0.2
powershell -File native\opcda\build-core-components.ps1   # Core Components (MIT) -> merge modules
powershell -File native\opcda\build.ps1                   # servidor DA + clientes de teste
powershell -File installer\virtual-plant\build.ps1       # MSI em installer\virtual-plant\out
```

## Instalar, diagnosticar e reverter

```powershell
msiexec /i CoreMiner-VirtualPlant-0.4.1-x64.msi /l*v instalacao.log          # com registro COM
msiexec /i CoreMiner-VirtualPlant-0.4.1-x64.msi REGISTER_COM=0               # sem registrar o COM
powershell -File "C:\Program Files\CoreMiner\opcda\Diagnose-VirtualPlant.ps1"  # somente leitura
powershell -File "C:\Program Files\CoreMiner\opcda\Register-DaServer.ps1" [-Unregister]
msiexec /x CoreMiner-VirtualPlant-0.4.1-x64.msi                              # rollback: remove arquivos e registro
```

Requer administrador (registro em HKLM), Windows 10/11 x64 e .NET Framework 4.8. **Não** altera firewall, DCOM nem
políticas do Windows. Limite conhecido: os DLLs x86 do proxy/stub em `SysWOW64` podem permanecer após a desinstalação
(comportamento do Windows Installer com `WIN64DUALFOLDERS`; o registro COM é removido). Limpeza opcional: `Cleanup-OpcCoreComponents.ps1`
do repositório OPC-Classic-CoreComponents.

Integração ao instalador Inno Setup e ao fluxo de *release* é decisão do mantenedor (não alterada aqui).
