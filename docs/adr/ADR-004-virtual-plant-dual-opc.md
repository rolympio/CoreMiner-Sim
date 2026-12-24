# ADR-004 — Planta Virtual: simulação quase-estacionária no tempo com OPC UA e OPC DA nativos

- **Identificador:** `ADR-004`
- **Data:** 2026-12-24
- **Status:** Proposto (submetido a revisão do consultor e aprovação do mantenedor; nenhum merge sem aprovação)
- **Responsável:** Claude Code (implementação) — a decisão de escopo "OPC UA e OPC DA nativos desde a primeira versão" é do mantenedor (Ricardo Olympio de Freitas)
- **Branch:** `feature/virtual-plant`

## Contexto

O CoreMiner oficial é estacionário (`coreminer.project.simulate` / `solve_circuit`). O mantenedor quer uma
planta virtual que evolua no tempo, aceite comandos e publique tags para CLP/SCADA/MATLAB/Python por
**OPC UA e OPC DA Classic nativos, simultâneos**, sobre a mesma fonte de verdade da UI. Não são aceitáveis:
cliente DA no lugar de servidor, gateway UA→DA, XML-DA, nem REST rotulado de OPC.

## Decisões

1. **Modelo físico (regra 1 do AGENTS.md).** Nenhum solver novo. A cada passo o runtime monta um `Project`
   efetivo (alimentações/parâmetros operacionais efetivos) e chama `simulate()`. A dinâmica é
   **quase-estacionária**: atuadores e instrumentos seguem primeira ordem exata
   `x(t+dt) = alvo + (x(t) − alvo)·exp(−dt/τ)`; ruído instrumental é separado do estado físico
   (`.TRUE` × `.PV`). Constantes de tempo, ruídos e limites iniciais são **hipóteses classe D**. A camada de
   estados físicos com inventário (`dM/dt = entradas − saídas`) é um próximo Gate: exige equações novas
   (matriz de autoridade: **E**, revisão do consultor). Fechamento de massa no estado atual = resíduo global do solver.
2. **Runtime único e datastore de tags** (`coreminer.virtual_plant`): relógio determinístico por passo fixo,
   `RLock`, `snapshot()` consistente, revisão monotônica, auditoria de escritas por origem (ui/ua/da/schedule),
   falha do solver ⇒ tempo congelado + qualidade Bad + `reset` para recuperar. Modelos do usuário
   (`usuario.*`, `exec()` sem sandbox) são **bloqueados**.
3. **OPC UA:** `asyncua==3.0.1` (extra opcional `opc`, **LGPL-3.0-or-later** — compatível como dependência
   dinâmica de um produto AGPL-3.0). Escrita validada pelo runtime com StatusCode por item
   (`BadNotWritable/BadOutOfRange/BadTypeMismatch`), nunca Good para valor recusado. O ponto de extensão
   é a subclasse de `AttributeService.write` (API interna do asyncua; fixada na versão e coberta por teste).
   Endpoint `opc.tcp://127.0.0.1:<porta>/CoreMiner/VirtualPlant`, namespace `urn:coreminer:virtual-plant:1`,
   NodeIds string = tag id, `EngineeringUnits`/`EURange` publicados. Dropout de instrumento ⇒ `BadSensorFailure`; falha do solver ⇒ `BadDeviceFailure`.
4. **OPC DA nativo:** servidor COM **out-of-process** (`CoreMiner.OpcDa.exe`, .NET Framework 4.8, **x64**)
   sobre o *Softing OPC Classic SDK* (MIT, commit pinado `08f4b3e968acfce4b775299741cef1819e24fda1`;
   SDK em fim de vida desde 2022 — risco aceito e documentado). CLSID próprio
   `{BAFB31E8-AAEC-4392-8D10-04F574CC55A3}`, ProgID `CoreMiner.VirtualPlant.DA.1`, delimitador `.`,
   ItemIDs desconhecidos rejeitados (`OPC_E_UNKNOWNITEMID`). O DA lê/escreve o runtime por **IPC local**;
   **nunca** consulta o UA.
5. **IPC local (desvio consciente da sugestão de named pipe com ACL).** HTTP em `127.0.0.1`, porta efêmera,
   `Authorization: Bearer <token de 256 bits>` por sessão, entregue **só por variável de ambiente** ao
   processo auxiliar (e por arquivo `%LOCALAPPDATA%\CoreMiner\VirtualPlant\ipc.json` do usuário para
   ativação COM por cliente DA), `Host`/`Origin` verificados, sem servir páginas e sem registrar token.
   O vazamento de token do protótipo (token embutido em HTML sem autenticação) foi **eliminado**.
   Named pipe com ACL do mesmo usuário fica como endurecimento futuro; o limite de confiança é o mesmo
   (mesmo usuário Windows). *Consequência:* qualquer processo do mesmo usuário que leia o arquivo de
   descoberta ou o ambiente do DA pode usar o IPC — aceitável para laboratório local.
6. **Core Components (proxy/stub DCOM).** O instalador oficial exige login na OPC Foundation. O código é
   **MIT (OPC Foundation MIT License 1.00)** e está em `OPCF-Members/OPC-Classic-CoreComponents`
   (commit pinado `efe0d1d1ea86a8a727bf26a501a261765e836766`, EOL). O instalador do CoreMiner **embute módulos
   compilados do fonte** (merge modules) — **sem assinatura** (assinatura de código é despesa: decisão
   do mantenedor). *Limite conhecido:* binários não assinados e não idênticos ao instalador oficial.
7. **Bitness.** Servidor DA **x64**; clientes x64 **e x86** foram testados (proxy/stub x86 exercitado
   contra o servidor x64). O núcleo nativo é compilado com **CRT estático (`/MT`)**: depende só de DLLs do
   Windows; nenhum redistribuível VC++ é necessário. O wrapper .NET exige .NET Framework 4.8 (presente no Windows 10/11).
8. **Segurança.** Laboratório local por padrão; UA e IPC só em loopback — `host` fora de loopback é **recusado
   no código** até revisão do mantenedor (SignAndEncrypt, certificados/trust list, autenticação, ACL, DCOM
   mínimo). Nenhuma regra de firewall, DCOM ou política Windows é alterada. **Importante (revisão independente):** isso significa que o DCOM do servidor DA **herda os padrões de máquina do Windows** (auth CONNECT, impersonation IDENTIFY, permissões padrão); o produto **não** o restringe a acesso local. Uma tentativa de restringir via `CoInitializeSecurity` com SD local-only foi descartada (retornou `0x80070551` em todas as variantes testadas) e **não** está implementada. Antes de qualquer uso fora de uma máquina isolada: verificar `dcomcnfg` (permissões de acesso/ativação padrão), o firewall (porta 135/RPC dinâmico) e `netstat`. O IPC e o UA, esses sim, são loopback. Registro COM de teste é **por
   usuário (HKCU)**; registro de máquina (HKLM) só pelo instalador, por ação explícita.
9. **Configuração.** `VirtualPlantConfig` (Pydantic, `extra="forbid"`, `format_version` próprio = 1),
   separada do `Project` (formato 1 intocado), salva/carregada pela UI como JSON.

## Alternativas rejeitadas

- *Servidor DA próprio sobre as especificações COM:* muito mais código e risco; sem ganho enquanto o SDK MIT funcionar.
- *Toolkit comercial (Matrikon/Advosol/Technosoftware):* custo — exige autorização do mantenedor.
- *Gateway UA→DA / OpenOPC:* proibido pela decisão do mantenedor.
- *Python/COM puro (pywin32) para o DA:* inviável para as interfaces customizadas do DA.

## Riscos abertos (ver `docs/virtual_plant/EVIDENCE.md`)

SDK sem manutenção; Core Components não assinados; DCOM entre máquinas não testado nem habilitado;
`attribute_service` do asyncua é API interna; fidelidade dinâmica limitada (quase-estacionária, classe D);
nenhuma validação com dados industriais reais.
