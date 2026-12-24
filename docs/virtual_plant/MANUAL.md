# Planta Virtual CoreMiner — manual de uso (OPC UA + OPC DA)

> **PLANTA VIRTUAL / SIMULADO.** Experimental, hipóteses classe D. **Não validado com dados industriais reais.**
> Laboratório local: nada aqui deve ser ligado a rede OT real.

## 1. O que é

Uma aba da interface (**Virtual Plant / Simulação Dinâmica**) que pega o circuito aberto na aba de simulação,
o faz evoluir no tempo (atuadores e instrumentos de 1ª ordem, ruído, falhas, perturbações) e o publica como um
servidor **OPC UA** e um servidor **OPC DA Classic** ao mesmo tempo, sobre a **mesma fonte de verdade**.
Um CLP/softPLC, SCADA, MATLAB, Python ou app de terceiros lê instrumentos e escreve setpoints para testar
PID, fuzzy, MPC ou RL em ambiente simulado. O balanço físico é sempre o do solver oficial do CoreMiner.

## 2. Requisitos

| Item | UA | DA |
|---|---|---|
| Sistema | Windows/Linux/macOS | **Windows 10/11 x64** |
| Pacotes | `uv sync --extra opc` | build nativo (`native/opcda/build.ps1`) + OPC Core Components |
| Registro COM | — | por usuário (HKCU) ou máquina (HKLM, instalador) |

O instalador Windows (ver §9) traz tudo isso. Em desenvolvimento: VS 2022/2026 com C++ + ATL, .NET SDK.

## 3. Uso na interface

1. Abra/monte o circuito na aba **Process Simulation**.
2. Vá a **Virtual Plant / Simulação Dinâmica**. O circuito aberto é copiado (o projeto não muda).
3. Ajuste passo, constantes de tempo, ruído, perturbação, semente, velocidade (0,1×–10×), porta UA e
   quais servidores ligar. **Salvar/Carregar configuração** grava um JSON com `format_version: 1`.
4. **Iniciar** sobe a sessão. Se um servidor obrigatório não ficar pronto, **nada** fica ativo e o erro é exibido.
5. **Executar / Pausar / Avançar um passo / Resetar / Encerrar**. Status separado para UA e DA, tempo
   simulado, velocidade, *overruns* e maior tempo de passo.
6. A tabela mostra cada tag com valor, unidade, qualidade, limites, RO/RW, **NodeId UA**, **ItemID DA** e
   timestamp; pesquisa/filtro por grupo; marque até 6 tags para a tendência; **Aplicar** escreve um setpoint.
7. **Exportar** gera CSV das tags e da tendência (primeira linha: banner PLANTA VIRTUAL / SIMULADO).
8. **Encerrar** (ou fechar o app) derruba UA, DA e IPC sem processos ou portas órfãos.

### Linha de comando

```powershell
uv run python -m coreminer.virtual_plant --protocol both --ua-port 4840 --speed 1
# --protocol ua|da|both|engine ; --project projeto.json ; --step 1 ; --noise 0.01 ; --no-run
```

## 4. Modelo de tags

IDs estáveis, níveis separados por `.`. Os nomes de cada nível são **codificados em percentual** (RFC 3986): espaços, acentos, parênteses, `%` e o próprio `.` viram `%XX` (ex.: `Cv%20no%20underflow%20%28%25%29`; `moinho.1` vira `moinho%2E1`):

| Padrão | Acesso | Significado |
|---|---|---|
| `Feed.<unidade>.<porta>.Solids.SP` / `.Water.SP` | **RW** (limitado) | comando do atuador |
| `Feed.…​.ACT` | RO | valor efetivo aplicado ao solver (atuador de 1ª ordem) |
| `Unit.<unidade>.<parâmetro>.SP/.ACT` | RW/RO | parâmetros operacionais mapeados explicitamente |
| `Stream.<unidade>.<porta>.<grandeza>.TRUE` | RO | estado físico do solver (sem ruído) |
| `Stream.…​.PV` | RO | instrumento simulado (atraso + ruído + falhas) |
| `Indicator.<unidade>.<indicador>.TRUE/.PV` | RO | indicadores calculados pelo núcleo |
| `Simulation.Time_s`, `Simulation.Residual_tph` | RO | relógio simulado e resíduo global do solver |

Só `.SP` é gravável. Grandezas por corrente: `solids_tph, water_tph, solids_percent, pulp_density_t_m3, p80_um,
fe_percent, sio2_percent, fe_recovery_percent`.

## 5. Endereçamento

* **UA** — endpoint `opc.tcp://127.0.0.1:4840/CoreMiner/VirtualPlant` (loopback, sem segurança, só laboratório);
  namespace `urn:coreminer:virtual-plant:1` (índice 2); NodeId string = tag id, ex.
  `ns=2;s=Feed.misturador.first.Solids.SP`. Hierarquia: `Objects/CoreMiner/Feed/misturador/first/Solids/SP`.
  `EngineeringUnits` e `EURange` como propriedades.
* **DA** — ProgID `CoreMiner.VirtualPlant.DA.1`, CLSID `{BAFB31E8-AAEC-4392-8D10-04F574CC55A3}`, espaço de
  endereços **hierárquico**, delimitador `.`; ItemID = tag id (`Feed.misturador.first.Solids.SP`).
  Tipo `VT_R8`; qualidade OPC (192 = Good); `FILETIME` UTC.

### Códigos de erro

| Situação | UA | DA |
|---|---|---|
| tag somente leitura | `BadNotWritable` | `OPC_E_BADRIGHTS` (0xC0040006) |
| fora dos limites / NaN / Inf | `BadOutOfRange` | `OPC_E_RANGE` (0xC004000B) |
| tipo errado (texto) | `BadTypeMismatch` | `OPC_E_BADTYPE` ou `DISP_E_TYPEMISMATCH` (0x80020005) |
| tag inexistente | `BadNodeIdUnknown` | `OPC_E_UNKNOWNITEMID` (0xC0040007) |
| falha do solver | `BadDeviceFailure` (leitura) | qualidade `BAD_DEVICE_FAILURE` |
| instrumento em *dropout* | `BadSensorFailure` | qualidade `BAD_SENSOR_FAILURE` |
| IPC/sessão perdida | — | qualidade `BAD_NOT_CONNECTED` e o servidor DA encerra |

Política de escrita: **último comando vence**, validado na fonte única e auditado (origem `ui|ua|da|schedule`).

## 6. Tutorial — cliente UA

* **Python:** `uv run python scripts/virtual_plant/pid_demo.py` (PI externo em malha fechada, gera relatório).
* **UaExpert / outro cliente:** conecte no endpoint acima (Security: None), navegue `CoreMiner`, arraste
  `…/Solids/SP` e `…/Solids/ACT` ao painel de dados e escreva em `SP`.
* **Cliente independente de validação:** `node scripts/virtual_plant/ua_node_client.mjs <endpoint>` (node-opcua).

## 7. Tutorial — cliente DA

* Qualquer cliente OPC DA 2.x/3.0 (Matrikon Explorer, Kepware QuickClient, MATLAB OPC Toolbox, Python/OpenOPC) em
  **x64 ou x86**: servidor `CoreMiner.VirtualPlant.DA.1` no computador local.
* **Cliente de validação do projeto:** `native/opcda/.build/client-x64/CoreMiner.OpcDa.TestClient.exe scenario`
  (usa só as interfaces COM da OPC Foundation) ou `… read <tag>` / `… write <tag> <valor>`.
* Inicie a sessão **antes** do cliente: sem sessão ativa o servidor DA recusa a ativação COM.

## 8. Solução de problemas

| Sintoma | Causa provável / ação |
|---|---|
| Iniciar falha com "Servidor DA não confirmou prontidão" | `CoreMiner.OpcDa.exe` não encontrado/registrado, OPC Core Components ausentes ou porta/IPC bloqueada. A mensagem inclui as últimas linhas do processo |
| Cliente DA: `CO_E_SERVER_EXEC_FAILURE`/`REGDB_E_CLASSNOTREG` | servidor não registrado (`native/opcda/register-user.ps1` ou instalador) ou sessão não iniciada |
| Cliente DA: `E_NOINTERFACE` ao ligar | OPC Core Components (proxy/stub) ausentes |
| Cliente x86 não conecta | o pacote deve conter o proxy/stub **x86** (MSI x86-x64) |
| `BadDeviceFailure` em todas as tags | o solver falhou: veja o erro na aba, corrija e **Resetar** |
| Porta UA ocupada | outra instância/aplicativo; mude a porta na configuração |
| UA/DA exposto na rede | UA/IPC: **recusado por código** (loopback). DA: o DCOM usa os padrões de máquina do Windows (não endurecido pelo produto) — use apenas em máquina isolada e revise `dcomcnfg`/firewall |

Remover o registro por usuário: `powershell -File native\opcda\register-user.ps1 -Exe <exe> -Unregister`.

## 9. Instalador Windows

Ver `installer/README.md`: MSI (WiX 5.0.2) com o servidor DA, os OPC Core Components compilados do fonte,
registro COM **por ação explícita** (instalação por máquina requer administrador), diagnóstico
(`Diagnose-VirtualPlant.ps1`) e **rollback** (desinstalar remove CLSID, ProgID e arquivos).
**Limite:** MSI e binários **sem assinatura de código**; o SmartScreen avisará. Assinar é decisão (e custo) do mantenedor.
