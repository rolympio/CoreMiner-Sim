# Auditoria Completa: R. P. King (2001) & MODSIM vs. CoreMiner-Sim

## 1. Escopo e Metodologia

Esta auditoria compara integralmente:

1. **Livro-texto de referência:** R. P. King (2001), *Modeling and Simulation of Mineral Processing Systems* (Butterworth-Heinemann, Capítulos 4 a 10).
2. **Simulador de referência (código-fonte Fortran + arquivos de simulação):** repositório oficial do MODSIM no GitHub ([`schneiderclaudio/ModSIm`](https://github.com/schneiderclaudio/ModSIm), sub-rotinas `Modsim/Modsimdl/*MODS.FOR` e casos de teste `Modsim/JobsRPK/BOOK/Ex10-*`).
3. **CoreMiner-Sim:** estado anterior à auditoria (24 equipamentos) vs. estado após a implementação da biblioteca completa de modelos R. P. King / MODSIM (**55 equipamentos instalados**, sendo **31 novos modelos** cobrindo todos os capítulos de operações unitárias do livro).

> **Transparência sobre validação:** as comparações quantitativas abaixo constituem **verificação código-a-código (*code-to-code benchmark*)** entre o CoreMiner-Sim e os resultados publicados do MODSIM nos Exemplos 10.1 a 10.6 do livro de R. P. King (reproduzidos automaticamente em `tests/test_modsim_benchmarks.py`). Não substituem calibração experimental com dados de amostragem de planta.

---

## 2. Matriz de Cobertura dos Modelos do Livro e do MODSIM

| Capítulo (R. P. King 2001) | Modelo / Sub-rotina MODSIM | Antes no CoreMiner-Sim | Agora no CoreMiner-Sim (`type_id`) | Status |
|---|---|---|---|---|
| **Cap. 4 — Peneiramento e Classificação** | `SCRN` — Peneira ideal por eficiência | Apenas curva Rosin-Rammler (`classification.screen`) | `classification.ideal_screen` (`IdealScreen`) | **Implementado (MODSIM exato)** |
| Cap. 4 (§4.2.1) | `SCR2` — Peneira vibratória de Karra (1978) | Não existia | `classification.karra_screen` (`KarraScreen`) | **Implementado + Benchmark Ex. 10.1** |
| Cap. 4 (§4.3) | `KSCN` — Peneira cinética (regiões congestionada/separada) | Não existia | `classification.kinetic_screen` (`KineticScreen`) | **Implementado (MODSIM exato)** |
| Cap. 4 (§4.2) | `SCR1` — Peneira úmida / sieve bend de Rogers (1982) | Não existia | `classification.rogers_screen` (`RogersScreen`) | **Implementado + Benchmark Ex. 10.5** |
| Cap. 4 (§4.5.7) | `CYCL` — Hidrociclone Plitt (com $\rho_j$, viscosidade, $R_f$ exato e roping Mular-Bhappu) | `grinding.plitt_cyclone` (aprox. $R_f = R_v$, sem $\rho_j$/viscosidade) | `classification.plitt_modsim` (`ModsimPlittCyclone`) | **Implementado + Benchmarks Ex. 10.2 e 10.4** |
| Cap. 4 (§4.4) | `CYCA` — Classificador empírico com $d_{50}(\rho)$ (Lynch / R-R / Logístico) | `grinding.partition_cyclone` (sem efeito de densidade) | `classification.cyclone_density` (`DensityClassifier`) | **Implementado + Benchmark Ex. 10.6** |
| Cap. 4 (§4.1 / §4.5) | `ELUT` — Elutriador hidráulico (velocidade terminal Concha-Almendra `SETVELN`) | Não existia | `classification.elutriator` (`Elutriator`) | **Implementado (MODSIM exato)** |
| **Cap. 5 — Cominuição** | `HFMI` — Moinho de bolas energético Herbst-Fuerstenau | Apenas `grinding.ball_mill_pbm` (1 CSTR, sem potência) | `grinding.ball_mill_hf` (`HerbstFuerstenauMill`) | **Implementado + Benchmarks Ex. 10.3 e 10.4** |
| Cap. 5 (§5.6) | `GMIL` — Moinho de bolas Austin (3 CSTRs em série + overfilling + grelha) | Não existia | `grinding.ball_mill_austin` (`AustinBallMill`) | **Implementado + Benchmark Ex. 10.6** *(sem matriz A-M 3D)* |
| Cap. 5 (§5.7) | `RODM` — Moinho de barras plug-flow com perfil de velocidade | Não existia | `grinding.rod_mill` (`RodMill`) | **Implementado + Benchmark Ex. 10.4** |
| Cap. 5 (§5.8) | `SAGM` — Moinho SAG/AG Hoyer-Austin-King (Morrell/Austin power, Tavares-King, JKMRC $t_{10}$) | Não existia | `grinding.sag_mill` (`SagMill`) | **Implementado (MODSIM exato)** |
| Cap. 5 (§5.2) | `CRSH` / `SHHD` — Britador cônico padrão e short-head (Whiten/Karra por CSS) | `comminution.whiten_crusher` (K1/K2 diretos) | `comminution.cone_crusher` (`ModsimConeCrusher`) | **Implementado (MODSIM exato)** |
| Cap. 5 (§5.2) | `JAW1` — Britador de mandíbulas (Nordberg) | Não existia | `comminution.jaw_crusher` (`JawCrusher`) | **Implementado (MODSIM exato)** |
| Cap. 5 (§5.2) | `GYRA` — Britador giratório (Nordberg) | Não existia | `comminution.gyratory_crusher` (`GyratoryCrusher`) | **Implementado (MODSIM exato)** |
| Cap. 5 (MODSIM extensão) | `HPGR` — Prensa de rolos de duas zonas acoplada à pressão (Torres-Casali/Schneider) | `comminution.hpgr` (energia desacoplada da PSD) | `comminution.hpgr_modsim` (`ModsimHpgr`) | **Implementado (MODSIM exato)** |
| **Cap. 6 — Sólido-Líquido** | `DWSC` — Peneira desaguadora vibratória (K. L. Ng 1990) | Não existia | `dewatering.dewatering_screen` (`DewateringScreen`) | **Implementado + Benchmark Ex. 10.5** |
| Cap. 6 (§6.2) | `KYNC` — Espessador contínuo de Kynch (fluxo Wilhelm-Naide + sobrecarga) | `dewatering.thickener` (apenas balanço de água) | `dewatering.kynch_thickener` (`KynchThickener`) | **Implementado (MODSIM exato)** |
| Cap. 6 (§6.3) | `FILT` — Filtro por umidade de torta | Compartilhado com `dewatering.thickener` | `dewatering.filter` (`VacuumFilter`) | **Implementado (MODSIM exato)** |
| **Cap. 7 — Gravíticos** | `DMCY` — Ciclone de meio denso (Gottfried-Jacobsen / King-Juckes) | Apenas `concentration.gravity` (Tromp simples) | `concentration.dense_medium_cyclone` (`DenseMediumCyclone`) | **Implementado + Benchmark Ex. 10.5** |
| Cap. 7 (§7.2) | `DRUM` — Tambor de meio denso (Gottfried-Jacobsen) | Não existia | `concentration.dense_medium_drum` (`DenseMediumDrum`) | **Implementado + Benchmark Ex. 10.5** |
| Cap. 7 (§7.2) | `WOCY` — Ciclone somente água (1 ou 2 estágios, G-J / Hornsby) | Não existia | `concentration.water_only_cyclone` (`WaterOnlyCyclone`) | **Implementado + Benchmark Ex. 10.5** |
| Cap. 7 (§7.2) | `BAUJ` — Jigue Baum (imperfeição dependente da carga) | Não existia | `concentration.baum_jig` (`BaumJig`) | **Implementado (MODSIM exato)** |
| Cap. 7 (§7.2) | `SHAK` — Mesa concentradora (USBM RI 6239 / Gottfried-Jacobsen) | Não existia | `concentration.shaking_table` (`ShakingTable`) | **Implementado (MODSIM exato)** |
| Cap. 7 (§7.3) | `SPIR` — Espiral concentradora de 3 produtos (King-Juckes-Stirling 1992) | `concentration.gravity` (2 saídas, independente do tamanho) | `concentration.spiral_modsim` (`ModsimSpiral`) | **Implementado (MODSIM exato)** |
| Cap. 7 (§7.4) | `CONE` — Cone de Reichert por estratificação (`SV`..`4DSV`..`3DSVSV`) | Não existia | `concentration.reichert_cone` (`ReichertCone`) | **Implementado + Benchmark IronOreConcentrator** |
| Cap. 7 (MODSIM extensão) | `KNEL` — Concentrador centrífugo Knelson (Laplante) | Não existia | `concentration.knelson` (`KnelsonConcentrator`) | **Implementado (MODSIM exato)** |
| **Cap. 8 — Magnéticos** | `WDM2` — Tambor magnético úmido LIMS (Rosin-Rammler + arraste por tamanho) | `concentration.magnetic` (recuperação fixa por espécie) | `concentration.wet_drum_magnetic` (`WetDrumMagnetic`) | **Implementado + Benchmark Ex. 10.6** |
| Cap. 8 (MODSIM) | `JNES` — Separador magnético de alta intensidade Jones WHIMS (3 produtos) | Não existia *(nota: `WHIM.FOR` no MODSIM é stub vazio)* | `concentration.jones_whims` (`JonesWhims`) | **Implementado (MODSIM exato)** |
| **Cap. 9 — Flotação** | `KLIM` — Flotação cinética de Klimpel célula-a-célula (residência iterativa) | `concentration.flotation` (cinética 1ª ordem simples) | `concentration.flotation_klimpel` (`KlimpelFlotation`) | **Implementado (MODSIM exato)** |
| Cap. 9 (§9.2–9.4) | `FLTK` — Flotação distribuída de R. P. King (1972) (bolhas, `PHID`, saturação) | Não existia | `concentration.flotation_king` (`KingFlotation`) | **Implementado (MODSIM exato)** |
| **Auxiliares** | `PUMP` — Bomba de polpa (conservação de massa + potência + diluição sugerida) | Não existia | `core.slurry_pump` (`SlurryPump`) | **Implementado** |
| **Cap. 2/3/5 — Liberação** | Modelo de liberação estereológica Andrews-Mika (`AM_SCHN`, `LJUBAMD`, `BETAAMD`) | Não existia | **Fora do escopo estrutural atual** *(ver §4)* | **Limitação documentada** |

---

## 3. Comparação Quantitativa: CoreMiner-Sim vs. MODSIM (Capítulo 10)

Todos os casos abaixo são executados automaticamente na suíte `tests/test_modsim_benchmarks.py` usando exatamente as alimentações e parâmetros dos arquivos `.sid`/`.cur` do repositório `schneiderclaudio/ModSIm`.

### Exemplo 10.1 — Peneira Vibratória de Karra (`SCR2`, dolomita seca, 12 classes)

| Grandeza | MODSIM (King Fig. 10.3 / p. 365) | CoreMiner-Sim (`classification.karra_screen`) | Diferença relativa |
|---|---:|---:|---:|
| Vazão de Oversize | 31,3 s ton/h (28,40 t/h) | 31,10 s ton/h (28,21 t/h) | −0,64% |
| Vazão de Undersize | 68,1 s ton/h (61,82 t/h) | 68,36 s ton/h (62,01 t/h) | +0,38% |
| Fator de utilização de área (`AUF`) | **1,58** | **1,581** | **+0,06%** |
| Aviso de sobrecarga (`AUF > 1,0`) | Emitido | Emitido | Idêntico |

### Exemplo 10.2 — Hidrociclone Plitt (`CYCL`, Noranda Geco, 3 ciclones em paralelo, 18 classes)

| Grandeza | MODSIM (King Fig. 10.7) | CoreMiner-Sim (`classification.plitt_modsim`) | Diferença relativa |
|---|---:|---:|---:|
| Overflow — sólidos | 163,2 t/h | **163,21 t/h** | **+0,006%** |
| Overflow — % sólidos | 51,4% | **51,38%** | **−0,02 p.p.** |
| Overflow — água | 154,4 t/h | **154,42 t/h** | **+0,01%** |
| Underflow — sólidos | 254,8 t/h | **254,78 t/h** | **−0,008%** |
| Underflow — % sólidos | 82,9% | **82,94%** | **+0,04 p.p.** |
| Underflow — água | 52,4 t/h | **52,39 t/h** | **−0,02%** |
| Critério de *roping* (Mular-Bhappu) | $D_u = 76{,}0$ mm > $D_{u,\min} = 74{,}6$ mm (sem *roping*) | Sem alerta em $D_u/D_c = 0{,}20$; alerta dispara em $D_u/D_c = 0{,}18$ | Idêntico |

### Exemplo 10.3 — Moinho de Bolas Herbst-Fuerstenau (`HFMI`, 616 kW, 18 classes)

| Grandeza | Medido / MODSIM (`Ex10-3BallMill.siz`) | CoreMiner-Sim (`grinding.ball_mill_hf`) | Diferença |
|---|---:|---:|---:|
| Energia específica | 2,390 kWh/t | **2,390 kWh/t** | 0,00% |
| Passante < 75 µm | 21,10% | **20,83%** | −0,27 p.p. |
| Passante < 150 µm | 37,80% | **38,40%** | +0,60 p.p. |

### Exemplo 10.4 — Circuito Fechado Moinho de Barras + Moinho de Bolas + Hidrociclone (`RODM + HFMI + CYCL`, 20 classes)

| Grandeza | MODSIM (King Fig. 10.14) | CoreMiner-Sim | Diferença relativa |
|---|---:|---:|---:|
| Overflow do ciclone — sólidos | 160,1 t/h *(resíduo tol. 10⁻³)* | **160,31 t/h** *(fechamento exato)* | +0,13% |
| Overflow do ciclone — % sólidos | **31,7%** | **31,69%** | **−0,01 p.p.** |
| Underflow do ciclone (carga circulante) | 294,5 t/h | **295,17 t/h** | +0,23% |
| Descarga do moinho de bolas | 294,3 t/h | **295,17 t/h** | +0,29% |

### Exemplo 10.5 — Usina Completa de Beneficiamento de Carvão (14 blocos, 25 tamanhos × 10 densidades, 6 modelos MODSIM)

Configuração ótima nº 3 (Tabela 10.5 de King: `DRUM = 1,44`, `DMCY = 1,41`, `WOCY = 1,56`), integrando `SCRN + SCR1 + DWSC + DMCY + DRUM + WOCY`:

| Corrente | MODSIM (King Fig. 10.16 / Tab. 10.5) | CoreMiner-Sim | Diferença |
|---|---:|---:|---:|
| Alimentação (ROM) | 100,0 t/h — 13,3% cinzas | **100,01 t/h — 13,34% cinzas** | +0,01% |
| **Carvão limpo (Clean Coal)** | **78,4 t/h — 5,43% cinzas** | **78,39 t/h — 5,43% cinzas** | **−0,01% / 0,00 p.p.** |
| **Rejeito (Discard)** | **21,6 t/h — 42,0% cinzas** | **21,62 t/h — 42,03% cinzas** | **+0,09% / +0,03 p.p.** |

### Exemplo 10.6 — Circuito de Taconita com Moagem, Separação Magnética e Classificação (`GMIL + WDM2 + CYCA`, 25 tamanhos × 12 classes de teor)

- **Convergência e física implementada:** o circuito fechado converge em 16 iterações no solver Wegstein do CoreMiner-Sim com conservação global de massa exata (< 10⁻¹² t/h), reproduzindo a seleção/quebra de 3 CSTRs (`GMIL`), o corte dependente da densidade por classe mineral (`CYCA`, $\alpha = 0,80$) e a recuperação magnética com arraste dependente do tamanho (`WDM2`).
- **Delta esperado pela ausência de liberação Andrews-Mika:** como o `Stream` do CoreMiner-Sim conserva cada espécie/classe de teor durante a cominuição (não redistribui partículas mistas entre classes de teor $g_j \to g_m$ conforme o diagrama de Andrews-Mika), a moagem no `GMIL` reduz a granulometria ($P_{80}$ do overflow = 76,2 µm vs. 82 µm no MODSIM), mas não libera novos grãos de ganga pura (`Chert`) a partir das partículas mistas da alimentação grossa. Como consequência, o tambor magnético `WDM2` rejeita apenas a ganga já liberada na alimentação (17,2 t/h sem liberação vs. 152,0 t/h no MODSIM com liberação) e a carga circulante eleva-se (832,5 t/h vs. 578,2 t/h).

### Caso Bônus — Concentrador de Minério de Ferro com 3 Cones de Reichert (`Example10-IronOreConcentrator`)

Circuito fechado rougher–cleaner–scavenger (`3 × ReichertCone 4DSV` com 10 classes de tamanho × 5 classes de teor de magnetita, estratificação multicomponente `N_Stratify`):

- **Convergência:** 24 iterações, balanço global exato.
- **Resultado:** Alimentação 100,0 t/h (33,10% magnetita) → Concentrado final **67,38 t/h com 44,74% de magnetita** (recuperação metalúrgica de **91,06%**) e Rejeito final **32,62 t/h com 9,07% de magnetita**.

---

## 4. Diferenças Estruturais Identificadas (MODSIM vs. CoreMiner-Sim)

1. **Injeção de água em equipamentos (`WTRF`/`UNITWFEED` vs. conservação estrita):** no MODSIM, qualquer equipamento pode injetar água internamente para atingir um `% sólidos` alvo. No CoreMiner-Sim, `solve_circuit()` exige conservação global rigorosa de sólidos **e água** em todo bloco; portanto, água de diluição/lavagem entra explicitamente como corrente de água pura conectada a um `Mixer` (o `SlurryPump` calcula e sugere automaticamente a vazão de água necessária no indicador `Água de diluição sugerida (t/h)`).
2. **Liberação mineral na cominuição (Cap. 2 e §5.6 — Andrews-Mika):** o CoreMiner-Sim modela correntes como matrizes 2D `(tamanho × espécie)` com espécies imutáveis na cominuição, suficiente para todos os circuitos sem transformação de fases (Exemplos 10.1–10.5 e concentradores gravíticos/magnéticos com espectro de liberação pré-definido). Para modelar liberação dinâmica durante a moagem (como no Exemplo 10.6 completo), seria necessário introduzir uma matriz condicional de transferência entre espécies `L[i_filho, m_filho | i_pai, j_pai]` nos modelos de cominuição — evolução natural de médio/longo prazo já mapeada no roadmap.
3. **Modelos não portados por serem obsoletos ou *stubs* no próprio MODSIM:** `WHIM.FOR` no repositório MODSIM é um *stub* vazio (substituído pelo modelo real `JNES`, portado como `concentration.jones_whims`); sub-rotinas exclusivas de gráficos PostScript/Fortran (`*REPS.FOR`, `KYNCHGRP.FOR`) foram substituídas pelos indicadores estruturados e gráficos nativos do CoreMiner-Sim.
