---
status: active
audit_date: 2026-12-20
reference_commit: 6469e7500d944b3b1507787ca72f975587e79532
package_version: 0.3.0
---

# Limitações Conhecidas e Defeitos Auditados no CoreMiner-Sim

**Commit de referência:** `6469e7500d944b3b1507787ca72f975587e79532`  
**Data da auditoria:** 2026-12-20  
**Evidências utilizadas:** Auditoria estática integral de `src/coreminer/**`, `web/src/**`, `docs/licensing/**`, `.github/workflows/**` e execução de testes.

> **Regra da Fase Zero:** nenhum defeito abaixo foi corrigido no código-fonte nesta fase (somente documentado e priorizado para correção após aprovação do mantenedor).

---

## 1. Limitações Científicas e Físicas

1. **Ausência de validação industrial com dados reais de planta:** todos os 55 modelos e o CCDS contam apenas com verificação de software, sintética ou *code-to-code* (King Cap. 10).
2. **Sem liberação mineral (Andrews-Mika 3D):** `Stream` é 2D (`tamanho × espécie`); cominuição não transfere massa entre espécies (limita diretamente cenários como King Ex. 10.6 de taconita).
3. **Sem química genérica nem reativa:** `SpeciesSpec` possui apenas `fe_percent` e `sio2_percent` passivos para relatório; não há suporte nativo a Cu, Au, P, Al₂O₃, LOI, pH, Eh ou termodinâmica/lixiviação.
4. **Sem balanço térmico, gases ou queima de pelotas:** `Stream` não possui temperatura, entalpia nem fase gasosa; `BallingDisc` é puramente declarativo (Rosin-Rammler) e não prevê crescimento.
5. **Sem reologia / viscosidade dependente da polpa:** nenhum equipamento modela viscosidade em função de $C_v$ ou PSD; `PlittCyclone` ignora viscosidade e aproxima $R_w \approx R_v$.
6. **Flotação simplificada:** sem reagentes, pH, profundidade de espuma ou distribuição contínua de flotabilidade; `KlimpelFlotation` implementa CSTR 1ª ordem com $R_\infty$ (não Klimpel retangular); `KingFlotation` não possui arraste hidráulico (*entrainment*).
7. **Sem reconciliação de dados estatística (BILCO):** `measurements` não afeta cálculo; `calibrate_cyclone` opera em circuito aberto sem ponderação nem estimativa de incerteza/covariância.
8. **Sem simulação dinâmica, controle (PID/MPC), OPC UA ou modelos econômicos (CAPEX/OPEX/desgaste).**

---

## 2. Defeitos Pontuais Detectados no Código (para Backlog de Correção)

| Severidade | Local | Descrição Comprovada |
|---|---|---|
| **Alta (Segurança)** | `src/coreminer/template.py:157-192` | `build_template()` escreve `unit`, `port` e `species.id` sem forçar `cell.data_type = "s"`, permitindo **Excel Formula Injection** se nomes iniciarem com `=`, `+`, `-`, `@`. |
| **Alta (Segurança / DoS)** | `src/coreminer/mapping.py:63`, `template.py:225` | `iter_rows(values_only=True)` sem limite `max_row`/`max_col` e sem `book.close()` — vulnerável a **zip-bomb / OOM** em `.xlsx` < 2 MB. |
| **Alta (Científico)** | `src/coreminer/equipments/comminution.py:468` | Em `SagMill`, `cone_morrell = 0.5 * (p.centerline_length_m + p.belly_length_m)` **soma** em vez de subtrair (diferente de `cone_len` na linha 467), superestimando `Potência em vazio (kW)` e `Potência líquida Morrell (kW)`. |
| **Média (Segurança)** | `coreminer.spec:11`, `spreadsheet.py:212` | `defusedxml` não está explícito em `hiddenimports` nem testado no `smoke_exe.py`; sanitização CSV não cobre `\t`, `\r` nem espaço inicial antes de `=+-@`. |
| **Média (API)** | `src/coreminer/api.py:85-90` | `RuntimeError` (ex.: `calibration.py:78`) não tem handler HTTP → retorna `500` em vez de `400`. |
| **Média (Científico)** | `classification.py:104`, `gravity_models.py:733`, `dewatering.py:39` | Parâmetros declarados mas **inertes** (nunca lidos em `_calculate`): `IdealScreen.units_in_parallel`, `KnelsonConcentrator.units_in_parallel` e `DewateringScreen.screen_width_m`. |
| **Média (Científico)** | `comminution.py:243`, `gravity_models.py:385-392` | Constantes *hardcoded* de plantas específicas: *overfilling* em `AustinBallMill` fixo em `105.5 kg/s` (379,8 t/h) e degraus de `BaumJig` em `88.9–119.4 kg/s` absolutos. |
| **Média (Frontend)** | `web/src/MappingDialog.tsx:19` | `String.fromCharCode(64 + col)` gera caracteres inválidos (`[`, `\`, `]`, `^`) para colunas 27–30 do preview de 30 colunas. |
| **Baixa (Consistência)** | `comminution.py:307`, `flotation_magnetic.py:7`, `dewatering.py:372` | `RodMill.phi5` descrito como `φ1` mas normalizado em `5000 µm`; docstring de `KingFlotation` cita arraste inexistente; `VacuumFilter` limita água silenciosamente (diferente de `Thickener`). |

---

## 3. Limitações Numéricas e do Solver

1. **Tear streams por DFS dependente de ordem (`solver/circuit.py:90-109`):** sem decomposição em SCC (Tarjan) nem heurística de mínimo *feedback arc set*, podendo gerar mais cortes que o necessário em reciclos aninhados.
2. **Wegstein puramente 1D (`solver/fixed_point.py:75-85`):** ignora acoplamento cruzado (Jacobiano) entre classes granulométricas e água; não possui alternativa multivariada (Broyden / Anderson acceleration).
3. **Inicialização nula fixa (`x = 0`):** impede *warm-start* e falha na iteração 1 se um laço sem alimentação direta passar por equipamento que exija polpa não nula (ex.: `PlittCyclone`).
4. **Parâmetros do solver não expostos em `Project`/`simulate`:** `tolerance`, `relative_tolerance`, `max_iterations` e `damping` são fixos nos defaults quando chamados via `Project`/API.
5. **CCDS Etapa 1 (`coreminer.design`):** potência do moinho HF usa cinética demonstrativa (origem D) independente de `bond_wi_kwh_t`; busca usa `PartitionCyclone` ($R_w=0.2$) e só troca por `CycloneBattery` na confirmação; método `bayesian` leva ~220–240 s (custo $O(n^3)$) em execução HTTP síncrona sem cancelamento ou progresso.

---

## 4. Limitações de Arquitetura, Dados, Distribuição e Licenciamento

1. **Ausência de CLI e de API pública de pacote:** sem `[project.scripts]` em `pyproject.toml`; `src/coreminer/__init__.py` vazio.
2. **API 100% stateless, síncrona e sem autenticação:** imprópria para exposição em rede sem gateway/Entra ID, fila de jobs assíncronos e desativação de `user_models.py` (`exec()`).
3. **Importação de planilhas (`mapping.py`):** aceita apenas `.xlsx` (sem `.csv`/`.xls`), apenas 1 alimentação por vez, sem `measurements`, sem conversão de **% passante/retido acumulado** e sem re-malha automática (interpolação de peneiras).
4. **Ausência de assinatura digital (Code Signing)** no instalador Windows (`CoreMinerSim-Setup-*.exe`), bloqueado por SmartScreen/EDR corporativo.
5. **Conflito de licenciamento e versionamento em `6469e75`:** `LICENSE`/`pyproject.toml`/`README.md` declaram `AGPL-3.0-only` mantendo `version = "0.3.0"` (já publicada sob MIT), enquanto `LICENSING.md`/`RELEASE-GATES.md` declaram a transição ainda **bloqueada** (`MIT` vigente até fechamento de IP, SBOM Windows e revisão de dependências).
6. **Drift documental:** `ARCHITECTURE.md` (raiz), `README.md`, `CLAUDE.md`, `docs/importacao-excel.md`, `central-de-ajuda/README.md` e `coreminer-launch/` apresentam divergências de escopo, versão e licença face ao código atual.

## Planta Virtual (2026-12-24, ADR-004)
- Dinâmica **quase-estacionária** (sem estoque/transporte); constantes de tempo e ruídos são hipóteses classe D, **não validadas com dados industriais reais**.
- OPC UA/DA somente em **loopback** (laboratório); exposição em LAN/DCOM remoto foi recusada por código até revisão de segurança do mantenedor.
- OPC DA: Softing OPC Classic SDK em **fim de vida** desde 2022; OPC Core Components compilados do fonte MIT (EOL), **sem assinatura**; MSI sem assinatura de código; servidor x64 (clientes x64 e x86 testados).
- A API `AttributeService.write` do asyncua é interna: fixada em 3.0.1 e coberta por teste.
- Nenhuma certificação OPC foi solicitada; "testado" refere-se aos clientes e versões listadas em `docs/virtual_plant/EVIDENCE.md`.
