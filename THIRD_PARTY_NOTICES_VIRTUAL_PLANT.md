# Avisos de terceiros — Planta Virtual (OPC UA/DA)

Arquivo novo; não altera `LICENSE`, `LICENSING.md` nem `docs/licensing/*`.

| Componente | Uso | Licença | Observação |
|---|---|---|---|
| **asyncua 3.0.1** (FreeOpcUa) | servidor OPC UA, extra opcional `opc` | **LGPL-3.0-or-later** | dependência dinâmica; sem modificação do código |
| **Softing OPC Classic SDK** (commit `08f4b3e9…`) | núcleo nativo `OTBux64.dll` + wrapper .NET do servidor DA | MIT (© 2021 Softing Industrial Automation GmbH) | **fim de vida desde 2022; sem garantia**. Código compilado do fonte pinado. Texto da licença: `LICENSE` do repositório do SDK |
| **OPC Classic Core Components** (commit `efe0d1d1…`) | proxy/stub DCOM, OpcEnum; RCWs `OpcComRcw` no cliente de teste | **OPC Foundation MIT License 1.00**, © 2005-2026 OPC Foundation | **EOL**; módulos compilados do fonte, **não assinados**, não idênticos ao instalador oficial assinado |
| **.NET Framework 4.8** | runtime do servidor DA | Microsoft (componente do Windows) | não redistribuído |
| **node-opcua-client 2.198.5** | cliente UA independente (somente teste/evidência) | MIT | não é distribuído no produto |
| **WiX Toolset 5.0.2** | construir o MSI | MS-RL | só ferramenta de build; **WiX 7 não usado** (exige aceitar EULA OSMF) |
| **Visual Studio / MSVC v143, ATL** | compilar o núcleo nativo | licença Microsoft (build) | CRT estático (`/MT`): o produto não exige redistribuível VC++ |

Nenhuma licença foi comprada, assinada ou aceita em nome do mantenedor. Distribuição comercial dos binários nativos
exige a revisão do mantenedor (matriz de autoridade: licenciamento = **E**).
