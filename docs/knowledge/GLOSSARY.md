---
status: active
audit_date: 2026-12-20
reference_commit: 6469e7500d944b3b1507787ca72f975587e79532
package_version: 0.3.0
---

# Glossário Técnico do CoreMiner-Sim

**Commit de referência:** `6469e7500d944b3b1507787ca72f975587e79532`  
**Data da auditoria:** 2026-12-20  
**Evidências utilizadas:** `src/coreminer/**`, `central-de-ajuda/fonte/`, `docs/models/*.md`, `docs/CCDS_SCIENTIFIC_REQUIREMENTS.md`.

---

| Termo | Definição no Contexto do CoreMiner-Sim |
|---|---|
| **Abertura (`apertures_um`)** | Abertura nominal de peneira em micrômetros (`µm`), sempre em ordem estritamente decrescente; $n$ aberturas definem $n+1$ classes (a última é o fundo). |
| **Arraste (*Entrainment*)** | Transporte não seletivo de partículas finas para a espuma da flotação proporcional à fração de água recuperada (`FlotationBank`); ausente em `KingFlotation`. |
| **Bateria em paralelo (`Parallel` / `units_in_parallel`)** | Divisão uniforme da alimentação por $N$ unidades idênticas e soma das saídas por $N$; coexistem 6 wrappers em `plant.py` e o parâmetro `units_in_parallel` nos modelos de King. |
| **Bypass ($R_w$ ou $R_f$)** | Fração de água (e de finos arrastados com ela) reportada ao underflow/oversize em classificadores. Em `PlittCyclone` usa-se $R_w \approx R_v$; em `SpeciesPlittCyclone` calcula-se $R_f$ exato descontando o volume de sólidos. |
| **Carga circulante (%)** | Razão mássica entre sólidos reciclados (ex.: underflow do ciclone) e sólidos da alimentação nova do circuito ($\times 100\%$). Limite padrão no CCDS: `400%` (origem D). |
| **CCDS** | *CoreMiner Circuit Design Studio* (`src/coreminer/design/`, `web/src/DesignStudio.tsx`): módulo de projeto inverso de circuito fechado de moagem (Etapa 1). |
| **Corrente (`Stream`)** | Objeto imutável contendo matriz 2D `solids_tph[classe, espécie]` (t/h) e `water_tph` (t/h), sobre uma malha `SizeGrid` e tupla `Species`. |
| **Corrente de rasgo (*Tear stream*)** | Aresta de retorno identificada via DFS (`solver/circuit.py:_tears`) onde o ciclo é aberto para iteração de ponto fixo. |
| **$d_{50c}$ (tamanho de corte corrigido)** | Diâmetro de partícula com 50% de probabilidade de ir ao underflow/oversize na curva corrigida (descontado o bypass de água), em `µm`. |
| **$E_p$ (erro provável)** | Medida de nitidez em separação densimétrica: $E_p = (\rho_{75} - \rho_{25})/2$ (em `t/m³`). |
| **Espécie (`Species` / `SpeciesSpec`)** | Componente mineral com densidade constante (`density_t_m3`); no `Project`, aceita teores passivos `fe_percent` e `sio2_percent` apenas para relatório. |
| **$F_{80}$ / $P_{80}$** | Abertura (`µm`) pela qual passam 80% em massa dos sólidos da alimentação ($F_{80}$) ou produto ($P_{80}$), interpolada em $\ln(d)$ sem extrapolação. |
| **Fatores F1–F4 de Plitt** | Fatores multiplicativos de calibração (`d50_factor`, `split_factor`, `sharpness_factor`, `pressure_factor`). Atenção: em `SpeciesPlittCyclone` (King `CYCL`), F2 é nitidez e F4 é split. |
| **Inerte (`_inert`)** | Alerta automático (`project.py:209`) quando equipamento de cominuição move `< 1%` da massa entre classes ou classificador não varia partição entre classes (`ptp < 0.01`). |
| **Memória de cálculo (`calc_memory`)** | Relatório JSON auditável gerado pelo CCDS (`design/memory.py`) contendo requisição integral, versão, commit git, tolerâncias, equações, referências e origens A–E. |
| **Modelo do usuário (`usuario.*`)** | Arquivo `.py` colocado na pasta local `modelos/` (`user_models.py`), executado via `exec()` com checagem de balanço e rastreamento SHA-256. Uso restrito ao desktop local. |
| **Origem de dado (A–E)** | Classificação de confiabilidade no CCDS: **A** medido, **B** comparável, **C** literatura, **D** hipótese/exemplo, **E** desconhecido. |
| **Passante acumulado (`passing_percent`)** | Percentual mássico de sólidos mais finos que cada abertura da malha. |
| **PBM (*Population Balance Model*)** | Balanço populacional em moagem relacionando alimentação e produto via função de seleção $S$ e função de quebra $B$. |
| **Resíduo de balanço (`Residual`)** | Diferença `entradas - saídas` (t/h) para cada espécie e água; se `global_residual.max_abs` ultrapassar a tolerância, o solver recusa a simulação com `UnitError`. |
| **Roping (cordão)** | Regime indesejável de descarga concentrada no ápex do hidrociclone; alertado em `PlittCyclone` quando $C_{v,\text{UF}} > 50\%$ e em `SpeciesPlittCyclone` pelo critério de Mular-Bhappu. |
| **Verificação vs. Validação** | *Verificação* comprova conservação de massa, consistência matemática e paridade *code-to-code*; *Validação* comprova aderência física contra dados industriais reais de planta (ainda ausente no CoreMiner-Sim). |
| **Wegstein** | Método de aceleração de ponto fixo componente a componente (`solver/fixed_point.py`) com amortecimento `0.5`, inclinação limitada a `[-5, 0.99]` e salvaguarda sem `clip(0)`. |
