# Roadmap e Backlog de Issues — CoreMiner Sim

Data: 11/12/2026. Base: [diagnóstico técnico](01_diagnostico_tecnico.md) (bugs B1–B10) e [evolução em engenharia de processos](02_evolucao_engenharia_processos.md).

**Pré-requisito de repositório:** decidir o merge da **PR #19** (`feat/modelos-do-usuario`, CI verde) na `main` antes de abrir branches novas, e adicionar `.manus/` ao `.gitignore`.

**Regras para todas as issues:**
- Respeitar as fronteiras de `ARCHITECTURE.md` (núcleo sem FastAPI; `api.py` fino; frontend sem cálculo de processo).
- Todo modelo físico novo ou alterado traz fonte bibliográfica verificada em `docs/models/`, faixa de validade com `warnings()`, teste de balanço de massa e caso de referência independente.
- Sempre que o contrato HTTP mudar, regenerar e versionar `web/openapi.json` e `web/src/api/schema.d.ts` (`npm run gen:api --prefix web`).
- Todas as verificações do CI passam (`ruff`, `mypy`, `pytest`, `eslint`, `prettier`, `vitest`, `tsc`, `build`).

---

## Quick Wins (curto prazo — estabilidade, correção física imediata e UX)

### QW-01 — Corrigir densidade de sólidos ($\rho_s$), indicadores e alertas hidráulicos no Plitt e em baterias paralelas
- **Objetivo:** eliminar o viés físico de −7,6% no `d50c` de polpas multiespécie (`B1`), propagar avisos de equipamentos em paralelo (`B3`), fechar o item P-006 da auditoria ($d_{50}$ efetivo) e alertar sobre condições hidráulicas fora de faixa (*roping*, pressão extrema, $C_v$ alto).
- **Arquivos impactados:** `src/coreminer/equipments/cyclones.py`, `src/coreminer/equipments/plant.py`, `docs/models/classificacao.md`, `tests/test_grinding.py`, `tests/test_plant.py`, `tests/golden_examples.json`.
- **Critérios de aceitação:**
  - [ ] `PlittCyclone.performance()` utiliza `feed.solids_density_t_m3` (densidade volumétrica/harmônica) em vez da média aritmética ponderada pela massa.
  - [ ] `PlittCyclone.indicators()` e `PartitionCyclone.indicators()` expõem `d50 efetivo (µm)`, `d50c (µm)`, `Rv (%)` / fração de água ao underflow, `% sólidos no underflow (massa)` e `Cv no underflow (%)`.
  - [ ] `PlittCyclone.warnings()` alerta quando a pressão está fora de `30–250 kPa`, quando `Cv` da alimentação > `40%` ou quando `Cv` do underflow > `50%` (risco de *roping*).
  - [ ] `Parallel.warnings()` delega para `unit.warnings(part)` para que nenhuma bateria descarte avisos do equipamento individual.
  - [ ] Teste dedicado com mistura 50/50 hematita/quartzo verifica que `rho_s` coincide com `feed.solids_density_t_m3` e que os avisos aparecem tanto no ciclone individual quanto na `CycloneBattery`.

### QW-02 — Habilitar calibração do Plitt para `CycloneBattery` e blindar otimizador
- **Objetivo:** resolver a contradição de uso real (`B2` e `B8`): permitir calibrar diretamente baterias de hidrociclones (incluindo pressão F4 opcional e guarda contra divisão por zero) e exibir os controles no inspetor da interface.
- **Arquivos impactados:** `src/coreminer/calibration.py`, `src/coreminer/api.py`, `web/src/Inspector.tsx`, `web/src/App.tsx`, `web/openapi.json`, `web/src/api/schema.d.ts`, `tests/test_calibration_api.py`.
- **Critérios de aceitação:**
  - [ ] `calibrate_cyclone` aceita `PlittCyclone` e `CycloneBattery` (dividindo a vazão por `units_in_parallel` no ajuste).
  - [ ] Guarda explícita contra `under.solids_total_tph == 0` dentro de `residuals()` em `fit_plitt_factors`.
  - [ ] Aceita pressão medida opcional (`pressure_kpa`) para calibrar `pressure_factor` (F4) simultaneamente com F1–F3.
  - [ ] A seção **Calibrar F1–F4** aparece no `Inspector.tsx` tanto para `grinding.plitt_cyclone` quanto para `classification.cyclone_battery`.
  - [ ] Teste de calibração em `CycloneBattery` recupera F1–F4 em dados sintéticos com erro < 1%.

### QW-03 — Enriquecer exportação Excel/CSV com indicadores, avisos, parâmetros e rastreabilidade
- **Objetivo:** tornar o relatório exportado auditável por engenheiros (`B6`), evitando que decisões sejam tomadas com planilhas sem indicadores operacionais, resíduos de balanço ou alertas de modelo não calibrado.
- **Arquivos impactados:** `src/coreminer/spreadsheet.py`, `src/coreminer/project.py`, `src/coreminer/api.py`, `tests/test_spreadsheet.py`.
- **Critérios de aceitação:**
  - [ ] `project.simulate()` preenche `example_units` diretamente (removendo a responsabilidade solta em `api.py:126` e eliminando a duplicação de `build_units()` em `project.py:242`).
  - [ ] `.xlsx` exporta abas: `Resumo e Avisos` (nome do projeto, data, versão do CoreMiner, iterações, resíduo global, avisos e equipamentos em valores de exemplo), `Correntes`, `Passante (%)`, `Indicadores por Equipamento` (incluindo resíduo por unidade) e `Parâmetros` (com `type`, `version` e `model_sha256` quando aplicável).
  - [ ] CSV inclui seções correspondentes ou mantém compatibilidade limpa com cabeçalhos claros.
  - [ ] Testes automatizados validam todas as abas e protegem contra injeção de fórmulas em nomes de equipamentos/avisos.

### QW-04 — Corrigir exibição de química parcial, versionamento do JSON e erros de `format_version`
- **Objetivo:** corrigir bugs de usabilidade e governança de arquivos (`B4`, `B7`, P-019 e P-020 da auditoria).
- **Arquivos impactados:** `src/coreminer/project.py`, `src/coreminer/api.py`, `web/src/Results.tsx`, `web/src/Inspector.tsx`, `web/src/model.ts`, `web/openapi.json`, `web/src/api/schema.d.ts`, `tests/test_project.py`, `web/src/model.test.ts`.
- **Critérios de aceitação:**
  - [ ] `Results.tsx` exibe `Fe (%)`, `SiO₂ (%)` e `Recuperação Fe (%)` de forma independente (mostrar `SiO₂ (%)` mesmo quando `fe_percent` não foi informado).
  - [ ] `UnitSpec` grava `model_version: str | None = None` ao salvar o projeto e emite aviso na simulação se a versão do equipamento instalado divergir da versão salva (fecha P-019).
  - [ ] Abrir um arquivo JSON com `format_version` não suportado retorna status `400` com mensagem clara em português informando a versão do arquivo e a versão suportada, em vez de 422 bruto do Pydantic (fecha P-020).
  - [ ] `unchanged_example_units` utiliza referência em cache em vez de reconstruir os 3 projetos exemplo a cada chamada.

### QW-05 — Redimensionamento seguro ao editar malha de peneiras ou espécies na interface
- **Objetivo:** impedir que alterar peneiras ou minerais no painel de projeto quebre todas as matrizes de alimentação e equipamentos (`B5`).
- **Arquivos impactados:** `web/src/model.ts`, `web/src/App.tsx`, `web/src/Inspector.tsx`, `web/src/model.test.ts`.
- **Critérios de aceitação:**
  - [ ] Ao adicionar/remover espécies, as matrizes `feeds.solids_tph` e vetores por espécie (`recovery_to_concentrate`, `rate_per_min`, `recovery`) são ajustados automaticamente (com preservação das colunas existentes e zeros/padrões nas novas) e o usuário recebe notificação clara.
  - [ ] Ao alterar `apertures_um`, `feeds.solids_tph` é redistribuído de forma conservativa (preservando tonelagem total por espécie) e matrizes de tamanho (`BallMill`) são sinalizadas/atualizadas sem erro silencioso.
  - [ ] Testes unitários em `web/src/model.test.ts` cobrem adição/remoção de espécies e alteração de malha.

### QW-06 — Tolerância relativa + absoluta no solver Wegstein e gráfico de convergência
- **Objetivo:** tornar a convergência numericamente robusta em qualquer escala (de bancada `0,01 t/h` a grandes usinas `15.000 t/h`) e dar visibilidade ao histórico de convergência já devolvido pela API.
- **Arquivos impactados:** `src/coreminer/solver/fixed_point.py`, `src/coreminer/solver/circuit.py`, `web/src/Results.tsx`, `tests/test_fixed_point.py`, `tests/test_circuit.py`.
- **Critérios de aceitação:**
  - [ ] `solve_fixed_point` usa critério combinado `|f - x| <= atol + rtol * max(|x|, |f|)` (ex.: `atol=1e-9`, `rtol=1e-7`), mantendo `global_residual` coerente com a escala das alimentações.
  - [ ] Testes cobrem circuitos idênticos escalados em `0,01 t/h` e `10.000 t/h` convergindo em número comparável de iterações.
  - [ ] `Results.tsx` exibe (em seção expansível) o gráfico SVG em escala logarítmica de `residual_history` quando houver reciclo.

### QW-07 — Anotações de correntes no fluxograma e seletor de correntes no gráfico PSD
- **Objetivo:** aumentar drasticamente a legibilidade de engenharia no editor visual, permitindo inspecionar o processo diretamente sobre o fluxograma e comparar curvas granulométricas de correntes internas.
- **Arquivos impactados:** `web/src/App.tsx`, `web/src/Results.tsx`, `web/src/PsdChart.tsx`, `web/src/UnitNode.tsx`, `web/src/tokens.css`.
- **Critérios de aceitação:**
  - [ ] Botão de alternância no cabeçalho permite exibir etiquetas nas setas do fluxograma com `t/h`, `% sólidos`, `P80` e (quando houver) `Fe% / SiO₂%`.
  - [ ] Blocos com `warnings` aparecem destacados em âmbar no fluxograma com tooltip do aviso.
  - [ ] `PsdChart` permite marcar/desmarcar **qualquer corrente** da simulação (alimentações, produtos e correntes internas como descarga do moinho e underflow do ciclone).
  - [ ] Indicador de **Carga Circulante (%)** é exibido automaticamente para laços de moagem/pelotamento.

### QW-08 — Alertas de granulometria fora de faixa na flotação/gravítico e recarga a quente de modelos do usuário
- **Objetivo:** evitar resultados enganosos como o exemplo atual `iron_ore_project()` flotando areia de `662 µm` sem aviso, e melhorar a ergonomia de `user_models` (`B9`).
- **Arquivos impactados:** `src/coreminer/equipments/iron_ore.py`, `src/coreminer/equipments/plant.py`, `src/coreminer/user_models.py`, `src/coreminer/api.py`, `src/coreminer/example.py`, `web/src/App.tsx`, `tests/test_iron_ore.py`, `tests/test_user_models.py`.
- **Critérios de aceitação:**
  - [ ] `FlotationBank.warnings()` alerta quando $P_{80}$ da alimentação exceder `212 µm` (limite físico de flotabilidade de quartzo) ou quando `solids_percent` estiver fora da faixa usual (`15–55%`).
  - [ ] `VerticalMill.indicators()` reporta também o `P80 real (µm)` da corrente de saída e emite aviso quando o recorte `np.maximum` divergir > 5% do P80 de Bond (`B10`).
  - [ ] `POST /api/user-models/reload` recarrega a pasta `modelos/` sem reiniciar o executável, e `user_models` passa a suportar função opcional `indicadores(entradas, p)` e `set_models_dir()` configurável via variável de ambiente em modo dev.
  - [ ] `iron_ore_project()` tem parâmetros de moagem/malha ajustados para entregar $P_{80}$ realista na flotação ou exibe o aviso de forma educativa e documentada.

---

## Médio Prazo (novos módulos físicos, calibração real, KPIs energéticos e químicos)

### MP-01 — Química completa do minério de ferro e especificações comerciais de produto
- **Objetivo:** suportar todos os elementos relevantes em beneficiamento e pelotização (`Fe`, `SiO₂`, `Al₂O₃`, `P`, `Mn`, `PPC`, `CaO`, `MgO`, `TiO₂`), índices de basicidade, superfície específica Blaine estimada e verificação automática contra especificações de produto.
- **Arquivos impactados:** `src/coreminer/project.py`, `src/coreminer/sizing.py`, `src/coreminer/spreadsheet.py`, `web/src/Inspector.tsx`, `web/src/Results.tsx`, `web/openapi.json`, `web/src/api/schema.d.ts`, testes.
- **Critérios de aceitação:**
  - [ ] `SpeciesSpec` suporta `assays: dict[str, float]` mantendo retrocompatibilidade total com `fe_percent` e `sio2_percent` em projetos `format_version: 1`.
  - [ ] `StreamResult` reporta teores e recuperações para cada elemento configurado, além de `%-45 µm` e estimativa de superfície específica Blaine (cm²/g) claramente marcada como estimada.
  - [ ] Usuário pode definir limites de especificação no produto (ex.: `Fe >= 67%`, `SiO₂ <= 1,5%`, `Al₂O₃ <= 0,8%`) e ver status de conformidade na tabela e no Excel.

### MP-02 — Moagem realista: PBM acoplado à vazão/potência (Herbst–Fuerstenau / Austin) e remoagem fina (Rowland / Signature Plot)
- **Objetivo:** eliminar a invariância à vazão do `BallMill` e capacitar o simulador para estudos reais de carga circulante, potência e remoagem de *pellet feed*.
- **Arquivos impactados:** `src/coreminer/equipments/grinding.py`, `src/coreminer/equipments/plant.py`, `docs/models/moagem.md`, `tests/test_grinding.py`, `tests/test_plant.py`.
- **Critérios de aceitação:**
  - [ ] `BallMill` ganha modo parametrizado (funções de Austin para $S_i$ e $B_{ij}$ + `holdup_m3` ou potência no eixo $P$ em kW) onde $\tau = V_{\text{hold-up}}/Q_{\text{polpa}}$ varia dinamicamente com a vazão e carga circulante, mantendo compatibilidade com o modo matriz direta.
  - [ ] Opção de taxa de quebra diferenciada por espécie mineral (ex.: fator relativo de moabilidade por espécie).
  - [ ] `BallMill` e `VerticalMill` reportam potência líquida (`kW`), energia específica (`kWh/t` alimentado) e suportam fator de finos de Rowland (EF5) e modo *Signature Plot* para remoagem fina (`< 75 µm`).
  - [ ] Caso de referência independente da literatura (ex.: Austin / Herbst–Fuerstenau) validado em teste automatizado.

### MP-03 — Classificação dependente de densidade e modelo de Nageswararao + curva de partição na UI
- **Objetivo:** representar a separação diferencial entre hematita (`5,26 t/m³`) e quartzo (`2,65 t/m³`) em ciclones e oferecer diagnóstico visual de curva de partição/Tromp.
- **Arquivos impactados:** `src/coreminer/equipments/cyclones.py`, `src/coreminer/equipments/plant.py`, `docs/models/classificacao.md`, `web/src/Results.tsx`, novo componente `web/src/PartitionChart.tsx`, testes.
- **Critérios de aceitação:**
  - [ ] `PlittCyclone` (e novo `NageswararaoCyclone`) oferecem opção de corte por espécie $d_{50c,k}$ ponderado por $(\rho_k - \rho_{\text{polpa}})^{-0,5}$, reproduzindo o enriquecimento de hematita no underflow.
  - [ ] `SimulationResult` ou endpoint auxiliar fornece a curva de eficiência real e corrigida por equipamento classificador/gravítico.
  - [ ] Novo gráfico `PartitionChart.tsx` na aba de resultados exibe curva real vs corrigida, $d_{50c}$, $d_{50}$ efetivo e *bypass* $R_w$.

### MP-04 — Flotação reversa por faixa granulométrica, célula a célula e arraste dependente de tamanho
- **Objetivo:** substituir a flotação insensível ao tamanho por um modelo útil para plantas de concentração de minério de ferro.
- **Arquivos impactados:** `src/coreminer/equipments/iron_ore.py`, `src/coreminer/equipments/plant.py`, `docs/models/concentracao.md`, `tests/test_iron_ore.py`.
- **Critérios de aceitação:**
  - [ ] Balanço resolvido **célula a célula** (atualizando vazão volumétrica e $\tau_k$ após cada célula quando `cell_volume_m3 > 0`).
  - [ ] Suporte a modificador cinético por tamanho $k_s(d)$ (penalizando quartzo grosso $> 150\text{ µm}$ e lamas $< 10\text{ µm}$) e fator de arraste dependente do tamanho $ENT(d)$ (Savassi/Kirjavainen).
  - [ ] Indicadores reportam recuperação verdadeira vs arraste mecânico por espécie e residência média real do banco.
  - [ ] Balanço de massa fecha abaixo de `1e-10 t/h` em todos os testes, com caso de referência documentado.

### MP-05 — HPGR acoplado à energia específica e Britador Whiten vinculado a CSS e potência
- **Objetivo:** tornar os equipamentos de britagem e prensagem responsivos às variáveis de ajuste de planta.
- **Arquivos impactados:** `src/coreminer/equipments/iron_ore.py`, `src/coreminer/equipments/plant.py`, `docs/models/britagem.md`, `tests/test_iron_ore.py`, `tests/test_plant.py`.
- **Critérios de aceitação:**
  - [ ] `Hpgr` acopla `specific_energy_kwh_t` à quebra da zona de compressão (maior energia gera produto mais fino de forma monotônica e calibrável) e emite aviso quando utilização da capacidade exceder `100%`.
  - [ ] `Crusher` permite parametrizar $K_1, K_2$ a partir de `css_mm` (opcional, mantendo modo direto), estima potência (kW) e alerta sobre sobrecarga de vazão.

### MP-06 — Reconciliação de balanço de massas e calibração multi-campanha com análise de incerteza
- **Objetivo:** permitir calibrar equipamentos diretamente a partir de dados brutos de campanhas de amostragem de planta/piloto com rigor estatístico (fechando P-002 e viabilizando P-004).
- **Arquivos impactados:** novo módulo `src/coreminer/reconciliation.py`, `src/coreminer/calibration.py`, `src/coreminer/api.py`, `web/src/Inspector.tsx`, testes.
- **Critérios de aceitação:**
  - [ ] Módulo `reconciliation.py` reconcilia vazões, PSD e teores medidos ponderados por desvios-padrão, retornando valores ajustados, desvios padronizados (*z-score*) e identificação de medições inconsistentes.
  - [ ] `calibration.py` suporta múltiplas campanhas simultâneas, calibração de `PlittCyclone`/`CycloneBattery` (F1–F4 com overflow + underflow + pressão), `BallMill` (Austin $S, B$), `Crusher` e `FlotationBank`.
  - [ ] Retorna matriz de correlação / desvio-padrão dos parâmetros via Jacobiano (`JᵀJ`), emitindo alerta automático quando o número de condição indicar não identificabilidade.
  - [ ] Suporte a validação cruzada / campanha *hold-out* reportando RMS de treino e RMS de validação.

### MP-07 — Balanço energético global, bomba de polpa, balanço hídrico e módulo de OPEX
- **Objetivo:** quantificar consumo específico elétrico (`kWh/t` ROM e `kWh/t` concentrado), consumo de água nova (`m³/t`) e custo operacional (`USD/t` ou `BRL/t` de concentrado).
- **Arquivos impactados:** novo equipamento `SlurryPump` em `src/coreminer/equipments/plant.py`, novo módulo `src/coreminer/economics.py`, `src/coreminer/project.py`, `src/coreminer/spreadsheet.py`, `web/src/Results.tsx`, testes.
- **Critérios de aceitação:**
  - [ ] Novo bloco `SlurryPump` calcula altura manométrica total (estática + perda de carga + pressão a jusante) e potência elétrica (kW).
  - [ ] `SimulationResult` consolida `total_power_kw`, `specific_energy_feed_kwh_t`, `specific_energy_product_kwh_t`, `makeup_water_m3_per_t_product` e `opex_per_t_product` (energia + corpos moedores + reagentes/aglomerante + água + rejeito).
  - [ ] Painel de resultados e Excel exibem decomposição de energia e OPEX por equipamento/categoria.

### MP-08 — Persistência de cenários, análise de sensibilidade (1D/2D), curva Teor×Recuperação e Sankey
- **Objetivo:** transformar a comparação de cenários em ferramenta real de tomada de decisão de engenharia.
- **Arquivos impactados:** `src/coreminer/project.py` (evolução para `format_version: 2` com migração automática da v1), novo módulo `src/coreminer/sensitivity.py`, `src/coreminer/api.py`, `web/src/App.tsx`, `web/src/Results.tsx`, novos componentes `web/src/SankeyChart.tsx` e `web/src/GradeRecoveryChart.tsx`.
- **Critérios de aceitação:**
  - [ ] Cenários nomeados (com parâmetros, resultados e indicadores) são salvos no `.json` do projeto com migração transparente de arquivos `format_version: 1`.
  - [ ] Endpoint `POST /api/sensitivity` executa varredura 1D/2D de parâmetros selecionados e retorna tabela de KPIs + dados para curva **Teor × Recuperação** e gráfico de sensibilidade.
  - [ ] `SankeyChart.tsx` renderiza fluxos proporcionais selecionáveis entre **massa de sólidos**, **Fe contido**, **água** e **energia elétrica (kW)**.
  - [ ] Solver de circuito aprimorado com decomposição SCC (Tarjan) + seleção de conjunto mínimo de *tears* e *warm-start* entre pontos de sensibilidade.

---

## Longo Prazo (liberação mineral, otimização automática, CAPEX e integração com PotGrate / planta)

### LP-01 — Modelagem de liberação mineral (partículas mistas / *middlings*)
- **Objetivo:** remover a hipótese irreal de liberação perfeita (100% hematita ou 100% quartzo), permitindo prever o teto real de teor × recuperação em itabiritos compactos e o ganho real de moer mais fino.
- **Arquivos impactados:** `src/coreminer/stream.py`, `src/coreminer/equipments/grinding.py`, `src/coreminer/equipments/iron_ore.py`, `src/coreminer/equipments/plant.py`, `docs/models/`.
- **Critérios de aceitação:**
  - [ ] Representação opcional de classes de composição/liberação (ex.: 5 a 11 bins de fração mineral liberada) compatível com o contrato `Stream` sem quebrar circuitos legados.
  - [ ] Modelo de liberação por cominuição (Wiegel ou King) transferindo massa de partículas mistas para liberadas à medida que o tamanho diminui.
  - [ ] Gravítico, magnético e flotação operam sobre a densidade/susceptibilidade/superfície efetiva de cada classe de composição.

### LP-02 — Separação magnética preditiva (WHIMS/LIMS) e equipamentos de cominuição faltantes (SAG/AG e moinho de barras)
- **Objetivo:** cobrir integralmente os fluxogramas industriais de beneficiamento de minério de ferro no Brasil e no exterior.
- **Arquivos impactados:** `src/coreminer/equipments/magnetic.py` (novo), `src/coreminer/equipments/grinding.py`, `docs/models/`, `web/src/icons.tsx`, `web/src/help.ts`, testes.
- **Critérios de aceitação:**
  - [ ] Modelo de separador magnético dependente de campo (Gauss/Tesla), susceptibilidade mineral, tamanho de partícula e vazão por matriz, com curva validada contra literatura/ensaio.
  - [ ] Modelos de moinho SAG/AG e moinho de barras integrados ao balanço de potência e granulometria.

### LP-03 — Modelo preditivo de pelotamento a frio e ponte de integração `CoreMiner-Sim → PotGrateSimulator`
- **Objetivo:** fechar a cadeia integrada **Beneficiamento → Pelotamento → Queima (Pot Grate / Grelha Móvel)** entre os aplicativos do ecossistema.
- **Arquivos impactados:** `src/coreminer/equipments/pelletizing.py`, novo módulo `src/coreminer/interop_potgrate.py`, `src/coreminer/api.py`, `web/src/App.tsx`, testes.
- **Critérios de aceitação:**
  - [ ] `BallingDisc` oferece modo semi-empírico sensível à umidade, Blaine, dosagem de aglomerante e taxa de retorno da peneira de rolos, calculando porosidade e densidade aparente da pelota verde.
  - [ ] Exportação direta de uma corrente de produto de pelotamento para um arquivo de entrada compatível com o `PotGrateSimulator` (curva Rosin–Rammler das pelotas verdes, umidade, composição química completa e teor de carbono/fundentes).
  - [ ] Teste de integração garante paridade de formato e unidades entre a saída do `CoreMiner-Sim` e o schema de entrada do `PotGrateSimulator`.

### LP-04 — Otimização operacional multiobjetivo com restrições
- **Objetivo:** encontrar automaticamente o ponto ótimo de operação (ex.: maximizar recuperação metálica ou margem líquida sujeito a `SiO₂ <= 1,5%`, `P80 <= 45 µm`, `pressão <= 150 kPa` e limites de capacidade).
- **Arquivos impactados:** novo módulo `src/coreminer/optimizer.py`, `src/coreminer/api.py`, `web/src/App.tsx`, novo painel de otimização na UI, testes.
- **Critérios de aceitação:**
  - [ ] Execução assíncrona em *background* com acompanhamento de progresso e cancelamento real (sem travar a API ou a interface).
  - [ ] Suporte a restrições de desigualdade sobre qualquer corrente ou indicador de equipamento e limites inferiores/superiores nas variáveis manipuladas.
  - [ ] Botão "Aplicar ponto ótimo" grava o cenário ótimo preservando o cenário base para comparação imediata.

### LP-05 — Módulo financeiro de apoio a CAPEX (VPL, TIR, Payback) e relatório executivo PDF
- **Objetivo:** traduzir ganhos metalúrgicos e energéticos simulados em métricas financeiras prontas para comitê de investimento (FEL1/FEL2).
- **Arquivos impactados:** `src/coreminer/economics.py`, novo módulo `src/coreminer/report.py`, `src/coreminer/api.py`, `web/src/Results.tsx`, testes.
- **Critérios de aceitação:**
  - [ ] Compara cenário "Base" × cenário "Projeto" com entrada de CAPEX, vida útil, TMA, preço de referência do minério e prêmios/penalidades por teor de Fe e SiO₂, calculando VPL, TIR e Payback descontado.
  - [ ] Gera relatório executivo exportável (HTML/PDF) contendo fluxograma, balanço de massa/químico, gráficos PSD/partição/Sankey, análise financeira e selo explícito do estado de validação/calibração do modelo.

### LP-06 — Validação industrial formal, assinatura de código e conector OPC UA (gêmeo digital / *soft sensor*)
- **Objetivo:** levar o CoreMiner Sim para uso contínuo em ambiente de planta industrial e governança de TI.
- **Arquivos impactados:** `docs/validation/`, `.github/workflows/ci.yml`, `coreminer.spec`, novo módulo opcional `src/coreminer/opcua_bridge.py`.
- **Critérios de aceitação:**
  - [ ] Caderno de validação publicado com pelo menos 2 conjuntos de dados industriais ou de planta piloto (moagem fechada + concentração de minério de ferro), com métricas de erro em campanha *hold-out*.
  - [ ] Executável Windows assinado digitalmente no pipeline de release.
  - [ ] Leitura assíncrona somente-leitura via OPC UA mapeando tags de planta (vazões, densidades, pressões, potências) para cenários de simulação em modo *shadow* / diagnóstico em tempo real.
