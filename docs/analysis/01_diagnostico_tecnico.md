# Diagnóstico técnico do CoreMiner Sim

Data: 11/12/2026. Base analisada: versão `0.1.0`, diretório local `D:\Projetos\CoreMiner-Sim` vinculado a `https://github.com/rolympio/CoreMiner-Sim`, branch `feat/modelos-do-usuario` no commit `a9385dd` (**PR #19 aberta**, CI verde; `main` em `133d9c4`, PR #18). Nenhum arquivo de código-fonte foi alterado.

Documentos relacionados: [evolução em engenharia de processos](02_evolucao_engenharia_processos.md) e [roadmap e backlog de issues](03_roadmap_e_issues.md).

---

## 1. Resumo executivo

O **CoreMiner Sim** é um simulador de processos minerais em regime permanente com arquitetura de software limpa, tipagem estrita, excelente disciplina de engenharia de software (98% de cobertura em Python, CI completo com empacotamento Windows offline) e transparência exemplar sobre proveniência das equações (`docs/models/`).

Por outro lado, sob a ótica de **simulação numérica aplicada a usinas de beneficiamento e pelotização de minério de ferro**, o estado atual é o de um **motor de balanço de massa granulométrico demonstrativo**, ainda **não calibrado nem validado com dados industriais reais**. A maioria dos equipamentos opera como divisores/curvas declaradas ou modelos simplificados desacoplados de variáveis operacionais críticas (vazão, potência, tamanho de partícula, liberação mineral, reagentes e reologia).

| Área | Maturidade | Principal limite atual |
|---|---|---|
| Núcleo de correntes e malha (`sizing.py`, `stream.py`) | Alta | Apenas sólidos (tamanho × espécie) e água; sem química completa, liberação, temperatura, gás ou reologia |
| Solver sequencial modular (`solver/`) | Média–Alta | Tolerância absoluta fixa em Wegstein; seleção de *tears* por DFS simples (dependente da ordem); sempre *cold-start* em zero |
| Cominuição (`grinding.py`, `iron_ore.py`, `plant.py`) | Média–Baixa | Moinho PBM insensível à vazão e sem potência; HPGR desacoplado de energia específica; Vertimill sem fatores de Rowland/Blaine |
| Classificação (`cyclones.py`, `iron_ore.py`) | Média | Erro de média aritmética em `rho_s` no Plitt (−7,6% em `d50c` em 50/50 hematita/quartzo); sem efeito de densidade ou *roping*; peneira sem área/carga |
| Concentração (`iron_ore.py`, `plant.py`, `separation.py`) | Baixa | Flotação e gravítico independentes do tamanho (ex.: exemplo de minério de ferro flota quartzo de 662 µm sem aviso); magnético é balanço declarado |
| Desaguamento e pelotamento (`iron_ore.py`, `pelletizing.py`) | Protótipo | Espessador/filtro sem dimensionamento; disco de pelotamento ignora alimentação, umidade, Blaine e aglomerante; sem queima |
| Calibração (`calibration.py`) | Protótipo | Restrita a 1 `PlittCyclone` individual (recusa `CycloneBattery`), 1 ponto operacional, só underflow, sem F4 (pressão) e sem reconciliação |
| Interface, cenários e exportação (`web/`, `spreadsheet.py`) | Média | Sem anotações nas correntes do fluxograma, sem curva de partição/Tromp, cenários voláteis (não salvam no JSON), Excel omite indicadores e avisos |
| Extensibilidade (`equipment.py`, `user_models.py`) | Média–Alta | Modelos `.py` só aceitam parâmetros `float` escalares, não expõem `indicators()` e exigem reiniciar o app ao editar |

---

## 2. Proposta e arquitetura

Simular fluxogramas de processamento mineral em regime permanente (cominuição, classificação, concentração, desaguamento e pelotamento a frio), empacotado como aplicativo local offline para Windows (`CoreMinerSim.exe` servindo API + interface web em `127.0.0.1`).

### 2.1 Stack tecnológica e estado do repositório

- **Backend (Python 3.12, gerenciado com `uv`):** NumPy, SciPy (`least_squares`), Pydantic v2, FastAPI + Uvicorn, `openpyxl` + `defusedxml`.
- **Qualidade Python:** Ruff (incluindo regras de segurança `S`/Bandit), `mypy --strict` (com `pydantic.mypy`), `pytest` + `pytest-cov`, `pip-audit`.
- **Frontend (`web/`, Node 26):** React 19, TypeScript 5.9 (estrito), Vite 8, React Flow (`@xyflow/react`), `openapi-typescript` + `openapi-fetch`, `lucide-react`, CSS tokens (`web/src/tokens.css`).
- **Qualidade Web:** ESLint 9 (`typescript-eslint`, `jsx-a11y`, `react-hooks`), Prettier, Vitest + Testing Library, `npm audit`.
- **Empacotamento e CI:** PyInstaller (`coreminer.spec`), verificação de licenças (`scripts/third_party_licenses.py`), teste de fumaça do `.exe` (`scripts/smoke_exe.py`) e GitHub Actions (`.github/workflows/ci.yml`: jobs `core`, `web`, `windows-package`).
- **Estado Git / GitHub:**
  - `main` está no commit `133d9c4` (PR #18 — Fase 0 da auditoria).
  - A branch local `feat/modelos-do-usuario` está sincronizada com `origin/feat/modelos-do-usuario` (`a9385dd`), com a **PR #19 aberta** no GitHub (`rolympio/CoreMiner-Sim`) e os 3 jobs de CI verdes.
  - Não há nenhuma Issue aberta ou fechada no GitHub até o momento.
  - A pasta `.manus/` existe localmente como arquivo não rastreado (não listada em `.gitignore`).

### 2.2 Mapa de módulos

| Camada | Arquivos principais | Responsabilidade |
|---|---|---|
| Núcleo de domínio | `src/coreminer/sizing.py`, `stream.py`, `equipment.py` | Malha granulométrica (`SizeGrid`), corrente imutável (`Stream`: matriz `[classes, espécies]` + `water_tph`), contrato de plugin (`Equipment`) com descoberta via `entry_points` em cache |
| Solver | `src/coreminer/solver/circuit.py`, `fixed_point.py` | Validação topológica, detecção de *tears* por DFS, ordenação topológica (`TopologicalSorter`), aceleração de Wegstein componente a componente e checagem de resíduo global/por unidade |
| Equipamentos nativos (24 tipos) | `src/coreminer/equipments/basic.py`, `grinding.py`, `cyclones.py`, `separation.py`, `pelletizing.py`, `iron_ore.py`, `plant.py`, `custom.py` | Misturador, divisor, PBM, ciclones (partição/Plitt), separador por recuperação, disco/peneira de rolos, britador Whiten, peneira vibratória, espiral, flotação (célula/banco), espessador/filtro, HPGR, moinho vertical, magnético, 6 baterias paralelas e separador personalizado |
| Modelos do usuário | `src/coreminer/user_models.py`, `examples/models/ciclone_neural.py` | Carrega arquivos `.py` da pasta `modelos/` como `usuario.<arquivo>`, com checagem de balanço por espécie/água, `FAIXAS` e hash SHA-256 |
| Orquestração, I/O e Calibração | `src/coreminer/project.py`, `example.py`, `calibration.py`, `spreadsheet.py`, `api.py`, `desktop.py` | Esquema JSON (`format_version: 1`), projetos exemplo (`grinding`, `iron_ore`, `pelletizing`), calibração de F1–F3 do Plitt, import/export CSV/XLSX, API REST local e empacotamento desktop |
| Interface Web | `web/src/App.tsx`, `Inspector.tsx`, `Results.tsx`, `PsdChart.tsx`, `model.ts`, `Grid.tsx`, `help.ts`, `icons.tsx` | Editor visual React Flow, formulários gerados por JSON Schema, tabela de resultados, gráfico PSD SVG próprio, comparação de cenários em memória, undo/redo |

### 2.3 Fluxo de dados

```text
Interface React Flow (web/src/App.tsx)
   │  toProject() -> JSON (format_version = 1)
   ▼
FastAPI local 127.0.0.1 (src/coreminer/api.py)
   ├─► POST /api/simulate ────────► project.simulate() ──► solver.solve_circuit() (Wegstein)
   ├─► POST /api/calibrate/plitt ─► calibration.calibrate_cyclone() (SciPy least_squares)
   ├─► POST /api/export/{csv,xlsx}► project.simulate() ──► spreadsheet.to_csv / to_xlsx
   └─► POST /api/import/feed ─────► spreadsheet.read_feed_table() (limite 2 MB, defusedxml)
```

As regras de fronteira definidas em `ARCHITECTURE.md` são bem respeitadas: o núcleo não importa FastAPI, `api.py` não executa física e o frontend não calcula processo (exceto `rmsDeviation` para exibição).

---

## 3. Modelagem física atual

### 3.1 Fenômenos implementados

| Fenômeno | Onde | Formulação atual |
|---|---|---|
| Malha granulométrica | `sizing.py` | Aberturas decrescentes em µm + classe de fundo; tamanho representativo por média geométrica; P80 por interpolação em `log(d)` sem extrapolação |
| Balanço de massa | `stream.py`, `solver/circuit.py` | Conservação de sólidos por espécie e água; volumes aditivos para densidade de polpa; verificação de resíduo global e por equipamento |
| Cominuição — Moinho de bolas | `equipments/grinding.py` | PBM em regime permanente (1 CSTR): $(I + \tau (I - B) S) p = f$ |
| Cominuição — Britador Whiten | `equipments/iron_ore.py` | $p = (I - C)(I - BC)^{-1}f$, classificação por $K_1, K_2, K_3$ e quebra tipo Reid–Stewart/Austin ($\phi, \gamma, \beta$) |
| Cominuição — HPGR | `equipments/plant.py` | Combinação linear de dois britadores Whiten (centro e bordas); indicadores de capacidade $Q = 3600 L s U \rho$, $\dot{m}$ e potência $P = E_{sp} \cdot T$ |
| Cominuição — Moinho vertical | `equipments/plant.py` | Equação de Bond com fator $f$: $P/T = f \cdot 10 W_i (1/\sqrt{P_{80}} - 1/\sqrt{F_{80}})$ projetado em curva Rosin–Rammler |
| Classificação — Partição / Peneiras | `equipments/cyclones.py`, `iron_ore.py`, `pelletizing.py` | Curva exponencial corrigida $E(d) = R_w + (1 - R_w)(1 - \exp(-\ln 2 \cdot (d/d_{50c})^m))$; peneira de rolos em dois cortes |
| Classificação — Plitt | `equipments/cyclones.py` | Correlações empíricas de Plitt (via SysCAD) para $d_{50c}$, $\Delta P$, $S/R_v$ e $m$, com fatores F1–F4 |
| Concentração — Gravítico | `equipments/iron_ore.py` | Curva de Tromp logística por densidade da espécie ($\rho_{50}, E_p$) |
| Concentração — Flotação | `equipments/iron_ore.py`, `plant.py` | Cinética de 1ª ordem em $N$ células CSTR em série $R = 1 - (1 + k\tau)^{-N}$ + arraste mecânico proporcional a $R_w$ |
| Concentração — Magnético / Recuperação | `equipments/plant.py`, `separation.py`, `custom.py` | Divisão mássica declarada por espécie e fração fixa de água |
| Desaguamento e Pelotamento | `equipments/iron_ore.py`, `pelletizing.py` | Espessador/filtro por recuperação de sólidos e `% sólidos` alvo; disco de pelotamento por Rosin–Rammler declarada |

### 3.2 Simplificações e desvios físicos que limitam a precisão

Os desvios abaixo foram **confirmados por leitura direta do código e verificação numérica executada sobre a base atual**:

1. **Erro na densidade de sólidos ($\rho_s$) do `PlittCyclone` (`equipments/cyclones.py:133`):**
   - O código calcula `rho_s` como **média aritmética ponderada pela massa** (`(mass * densities).sum() / mass.sum()`), ignorando `Stream.solids_density_t_m3` (que calcula corretamente a densidade volumétrica/harmônica `solids_total_tph / _solids_m3h`).
   - **Impacto medido:** para uma polpa 50/50% em massa de hematita (`5,26 t/m³`) e quartzo (`2,65 t/m³`), a densidade real dos sólidos é `3,524 t/m³`, mas o Plitt usa `3,955 t/m³` (**+12,2% de erro**), **subestimando `d50c` em 7,6%**.
2. **Invariância do `BallMill` à vazão e à carga circulante (`equipments/grinding.py:64-74`):**
   - O tempo de residência `residence_h` é constante e desacoplado da vazão volumétrica de polpa.
   - **Impacto medido:** simulando o exemplo padrão a `100 t/h` e a `1.000 t/h` (10× mais carga), o moinho entrega exatamente o mesmo **`P80 = 694,84 µm`**. Em circuito fechado, variar a carga circulante não altera $\tau$ no moinho; além disso, não há previsão de potência (Bond/Morrell) nem cinética distinta por mineral (quartzo vs hematita).
3. **Concentração cega à granulometria e à liberação mineral (`equipments/iron_ore.py:125-209`):**
   - `GravitySeparator`, `FlotationBank` e `MagneticSeparator` aplicam recuperação idêntica a todas as classes de tamanho e assumem espécies 100% liberadas (sem partículas mistas/*middlings*).
   - **Impacto medido no exemplo `iron_ore_project()`:** a polpa entra na flotação reversa com **`P80 = 661,98 µm`** (areia grossa, completamente inflotável em planta real), e o simulador reporta `Fe = 68,78%`, `SiO₂ = 1,61%` e `RecFe = 84,0%` com **zero avisos**. Todas as correntes pós-moagem (`espiral.tailings`, `flotacao.froth`, `filtro.underflow`, `filtro.overflow`) saem com o **exato mesmo `P80 = 661,98 µm`**.
4. **Flotação com residência fixa pela entrada do banco e arraste constante (`equipments/iron_ore.py:160-206`):**
   - Quando `cell_volume_m3 > 0`, `residence(feed)` usa a vazão volumétrica da **entrada do banco** para todas as $N$ células, ignorando a redução de vazão ao longo das células conforme massa e água saem na espuma (15–35% em flotação reversa de ferro).
   - O arraste mecânico (`entrainment * water_to_froth`) não varia com o tamanho de partícula (na prática, domina abaixo de 15–20 µm e é desprezível acima de 75 µm).
5. **HPGR e Britador desacoplados de variáveis operacionais (`equipments/plant.py:35-91`, `iron_ore.py:54-88`):**
   - No `Hpgr`, alterar `specific_energy_kwh_t`, `gap_mm` ou `roll_speed_m_s` altera apenas os indicadores, **nunca a curva granulométrica** do produto.
   - No `Crusher`, `K1` e `K2` não derivam da abertura fechada (CSS) e não há previsão de potência nem capacidade; a função de quebra usa a abertura inferior da classe (`apertures[j]`) como referência da partícula-mãe.
6. **Inconsistência no indicador de `P80` do `VerticalMill` e ausência de correções para remoagem fina (`equipments/plant.py:121-152`):**
   - A equação de Bond pura sem fatores de eficiência de Rowland (EF5 para $P_{80} < 75\text{ µm}$) é inadequada para remoagem de *pellet feed* ($25\text{–}45\text{ µm}$).
   - **Impacto medido:** com alimentação fina, o indicador reporta `P80 de Bond = 109,89 µm`, enquanto o produto efetivamente gerado sai com `P80 = 111,60 µm` devido à discretização em malha grossa e ao corte `np.maximum(target, original)`.
7. **Ausência de efeito de densidade e limites hidráulicos na classificação (`equipments/cyclones.py`):**
   - O ciclone aplica a mesma curva de partição para hematita (`5,26 t/m³`) e quartzo (`2,65 t/m³`), eliminando um fenômeno central na moagem de minério de ferro (sobremoagem preferencial da hematita por corte mais fino do mineral denso).
   - `PlittCyclone` usa `Rv` diretamente como fração de água ao underflow, não calcula $d_{50}$ efetivo (P-006 aberto), não monitora risco de *roping* (% sólidos vol./massa no underflow) nem faixa de pressão operacional (30–250 kPa), e não emite nenhum `warnings()`.
8. **Pelotamento puramente declarativo e ausência de propriedades térmicas/químicas (`equipments/pelletizing.py`, `stream.py`):**
   - `BallingDisc` substitui a granulometria por uma Rosin–Rammler fixa independentemente da carga circulante, umidade, Blaine ou dosagem de aglomerante.
   - `Stream` não transporta temperatura, entalpia, fase gasosa, superfície específica (Blaine), porosidade nem elementos químicos completos (apenas `fe_percent` e `sio2_percent` como metadados passivos de relatório).

---

## 4. Qualidade de código, bugs identificados, riscos e cobertura de testes

### 4.1 Estado atual das verificações (executadas em 11/12/2026)

Todas as suítes rodaram verdes localmente sobre o commit `a9385dd`:

| Verificação | Resultado | Detalhes |
|---|---|---|
| `uv run ruff check` | PASS | 0 apontamentos |
| `uv run mypy` (`strict = true`) | PASS | 0 erros em 50 arquivos |
| `uv run pytest` | PASS | **168 testes passaram em 6,48 s**, cobertura de **98%** (1.570 statements, 27 não cobertos) |
| `npm run lint` (`web/`) | PASS | ESLint (`--max-warnings 0`) + Prettier sem erros |
| `npm test` (`web/`) | PASS | **16 testes passaram** (5 arquivos) em 4,37 s |
| `npm run typecheck` (`web/`) | PASS | `tsc --noEmit` limpo |
| GitHub Actions (PR #19) | PASS | `core` (27 s), `web` (20 s), `windows-package` (1m28s) |

**Tempos medidos de simulação em processo (após cache de plugins do PR #19):** `grinding` = 3,5 ms (12 iterações, resíduo `2,21e-09 t/h`), `iron_ore` = 4,1 ms (7 iterações, resíduo `2,84e-14 t/h`), `pelletizing` = 1,0 ms (3 iterações, resíduo `8,53e-14 t/h`).

### 4.2 Bugs, inconsistências e dívidas técnicas encontrados no código

| ID | Severidade | Local | Achado verificado |
|---|---|---|---|
| **B1** | Alta | `equipments/cyclones.py:133` | `PlittCyclone` usa média aritmética por massa para `rho_s` em vez de `feed.solids_density_t_m3` (−7,6% de viés em `d50c` em mistura 50/50 hematita/quartzo). |
| **B2** | Alta | `calibration.py:73`, `web/src/Inspector.tsx:300` | `calibrate_cyclone` recusa `CycloneBattery` (`classification.cyclone_battery`), contradizendo a orientação do próprio `README.md` de usar bateria para vazões de planta. |
| **B3** | Média | `equipments/plant.py:175-208` | `Parallel` não sobrescreve `warnings()`: qualquer aviso emitido pelo modelo interno (ex.: faixa operacional ou *roping*) é silenciosamente descartado em baterias paralelas. |
| **B4** | Média | `web/src/Results.tsx:79` | `hasChemistry` checa apenas `fe_percent`: se o projeto informar somente `sio2_percent`, a coluna `SiO₂ (%)` nunca é renderizada. Em `Inspector.tsx:48`, o parser obriga informar densidade + Fe + SiO₂ juntos (rejeita apenas 2 números). |
| **B5** | Média | `web/src/Inspector.tsx`, `App.tsx` | Alterar aberturas de peneiras ou número de espécies em `ProjectSettings` **não redimensiona** `feeds.solids_tph`, matrizes do `BallMill` ou vetores de `SpeciesSplit`/`FlotationBank`; a simulação seguinte falha por incompatibilidade de dimensões. |
| **B6** | Média | `spreadsheet.py:86-119`, `api.py:131` | Exportação CSV/XLSX omite `unit_indicators` (pressão, potência, capacidade, d50c), `warnings`, `example_units`, resíduos de balanço, parâmetros dos equipamentos e versões/SHA-256. Além disso, `api.py:126` preenche `example_units` fora de `project.simulate()`. |
| **B7** | Média | `project.py:80, 242`, `api.py:126`, `example.py:189` | `build_units(project)` é chamado **duas vezes** por simulação (`solve` + `simulate`); `unchanged_example_units` reconstrói os 3 projetos exemplo em toda requisição `/api/simulate`. `UnitSpec` não grava `version` do equipamento no JSON (P-019 aberto) e `format_version != 1` devolve erro 422 bruto do Pydantic (P-020 aberto). |
| **B8** | Média | `calibration.py:46, 53` | Divisão por `under.solids_total_tph` sem guarda contra zero durante a busca do otimizador; resíduo de ajuste usa fração diferencial por classe enquanto o RMS exibido usa passante acumulado; não ajusta F4 (pressão) nem usa passante do overflow; não avalia identificabilidade/covariância dos parâmetros (P-002 parcial). |
| **B9** | Baixa–Média | `user_models.py:69-162`, `api.py` | Modelos do usuário suportam apenas parâmetros `float`, não suportam `indicators()`, exigem reiniciar o processo após edição (cache permanente em `_load()`), e `set_models_dir()` só é chamado em `desktop.py` (inativo em `uv run uvicorn coreminer.api:app`). |
| **B10** | Baixa | `equipments/plant.py:148-151`, `cyclones.py:199` | `VerticalMill.indicators()` reporta `P80 de Bond` teórico diferente do P80 real da corrente quando a malha ou o recorte `np.maximum` atua; `PlittCyclone.indicators()` não mostra `d50` efetivo (P-006 aberto), `Rv` nem `% sólidos` do underflow. |

### 4.3 Riscos numéricos, de arquitetura e de validação

1. **Tolerância absoluta no solver (`solver/fixed_point.py:53`):** o critério `max(|F(x) - x|) < 1e-7` está em `t/h` absolutos, não relativos. Em usinas de alta capacidade (`5.000–15.000 t/h`), `1e-7 t/h` equivale a `~1e-11` relativo (exigindo iterações extras próximas ao ruído de ponto flutuante); em ensaios piloto/bancada (`0,01–0,1 t/h`), `1e-7 t/h` é frouxo.
2. **Seleção de correntes de corte (*tears*) dependente da ordem (`solver/circuit.py:90-109`):** `_tears()` percorre `units` em ordem de inserção com DFS simples, sem decomposição em componentes fortemente conectados (SCC / Tarjan) nem busca de conjunto mínimo de cortes (Upadhye–Grens). Em fluxogramas complexos com reciclos aninhados (ex.: britagem + moagem + *cleaner/scavenger* de flotação), isso gera mais variáveis de corte do que o necessário e dificulta a convergência.
3. **Ausência de limite de tempo e *warm-start*:** `solve_circuit` sempre inicia em `x = 0` e executa até 1.000 iterações síncronas sem timeout por requisição na API.
4. **Cobertura de testes vs validação física (lacuna crítica P-004):** os 168 testes Python (98% de cobertura) garantem **verificação de software** (balanço de massa, contratos de API, regressão dos exemplos em `golden_examples.json`), mas há **zero validação contra dados industriais ou *benchmarks* externos independentes** (conforme registrado em `docs/models/classificacao.md`, o teste do Plitt apenas recalcula as mesmas equações).
5. **Cobertura de interface limitada:** apenas 16 testes no frontend (`web/`), cobrindo utilitários (`model.ts`, `history.ts`, `size.ts`, `icons.ts`) e 3 testes básicos de renderização em `App.test.tsx`; fluxos críticos como edição de matrizes, calibração, redimensionamento de malha e exportação não têm testes automatizados.
6. **Segurança e distribuição:** o executável Windows (`CoreMinerSim.exe`) ainda não possui assinatura digital; modelos do usuário rodam via `exec()` com acesso irrestrito à máquina (risco documentado e aceitável para uso local, mas incompatível com eventual implantação em servidor multiusuário).
