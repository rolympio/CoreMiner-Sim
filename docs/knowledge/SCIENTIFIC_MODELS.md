---
status: active
audit_date: 2026-12-20
reference_commit: 6469e7500d944b3b1507787ca72f975587e79532
package_version: 0.3.0
---

# Inventário Científico e Maturidade dos Modelos do CoreMiner-Sim

**Commit de referência:** `6469e7500d944b3b1507787ca72f975587e79532`  
**Data da auditoria:** 2026-12-20  
**Evidências utilizadas:** `pyproject.toml:19-74`, `src/coreminer/equipments/*.py`, `src/coreminer/calibration.py`, `src/coreminer/design/*.py`, `docs/models/*.md`, `docs/analysis/04_auditoria_livro_king.md`, `tests/test_ch10_benchmarks.py`.

---

## 1. Taxonomia de Classificação Científica

Cada capacidade do CoreMiner-Sim foi classificada rigorosamente segundo o estado efetivo no código-fonte:

- **`implementada`:** modelo completo e coerente com o seu contrato e referência bibliográfica/MODSIM declarada.
- **`parcial`:** implementação simplificada, estilizada, com omissões relevantes face à literatura clássica ou parâmetros declarados não utilizados.
- **`experimental`:** suposição autoral não validada em literatura ou constantes *hardcoded* de um equipamento específico.
- **`planejada`:** documentada como intenção futura (ex.: OPC UA, Caminho 3 IA de importação), sem implementação em `src/coreminer/`.
- **`inexistente`:** ausente no código-fonte.

> **Advertência científica global:** **nenhum** dos 55 modelos nativos nem o CCDS foi validado com dados industriais reais de planta (`README.md:69-71`, `docs/models/README.md:3`). Os benchmarks do Cap. 10 de King (`tests/test_ch10_benchmarks.py`) constituem verificação *code-to-code*, não validação física experimental.

---

## 2. Matriz de Capacidades Científicas

| Domínio / Modelo | Classificação | Implementação no Código | Divergências Literatura vs. Código |
|---|---|---|---|
| **Balanço de massa (sólidos por classe e espécie)** | `implementada` | `stream.py`, `solver/circuit.py:187-205`, `basic.py` | Conservação imposta globalmente e por equipamento; sem perdas/reações. |
| **Balanço de água** | `implementada` | `stream.py` (`WATER_DENSITY_T_M3=1.0`), `solver/circuit.py` | `SlurryPump` não injeta água (apenas sugere diluição); `VacuumFilter` limita água silenciosamente, enquanto `Thickener` levanta `ValueError`. |
| **Balanço de componentes (Fe, SiO₂)** | `parcial` | `project.py:36-37, 189-203` (`_add_grades`) | Apenas pós-processamento de relatório para `fe_percent` e `sio2_percent`; não suporta elementos arbitrários (Cu, Au, P, Al₂O₃) nem química reativa. |
| **Distribuições granulométricas** | `implementada` | `sizing.py` (`SizeGrid`) | Topo/fundo extrapolam pela razão das aberturas vizinhas; $P_{80}$ interpola em $\ln(d)$ sem extrapolação. |
| **Britagem (Whiten, Cone CSS, Mandíbula, Giratório)** | `implementada` | `iron_ore.py:57`, `comminution.py:705,785,843` | `whiten_crusher` usa quebra Reid-Stewart (embora comentada como "Austin"); britadores King usam média geométrica $\sqrt{d_i d_{i+1}}$; `example_params` com CSS/OSS milimétrico (1–2 mm). |
| **HPGR (`comminution.hpgr` e `hpgr_two_zone`)** | `experimental` / `implementada` | `plant.py:35`, `comminution.py:916` | `hpgr` usa dois britadores Whiten (suposição autoral; energia não altera PSD). `hpgr_two_zone` modela pré-britagem + compressão de leito (Schneider/MODSIM), sem efeito axial de bordas Torres-Casali; potência linear em $F_p$. |
| **Moagem de bolas PBM (`ball_mill_pbm`, `ball_mill_hf`, `ball_mill_austin`)** | `implementada` / `parcial` | `grinding.py:41`, `comminution.py:104,194` | `ball_mill_pbm` e `ball_mill_hf` usam 1 CSTR (sem RTD de 3 CSTRs). `ball_mill_austin` usa 3 CSTRs, mas tem *overfilling* *hardcoded* em `105.5 kg/s`, sem liberação Andrews-Mika e sem potência. |
| **Moagem de barras (`rod_mill`)** | `implementada` | `comminution.py:316` | Escoamento pistão exato via `expm`; docstring de `phi5` diz `φ1` mas normaliza em `5000 µm`. |
| **Moagem SAG (`sag_mill`)** | `parcial` | `comminution.py:408` | **Bug detectado (`comminution.py:468`):** `cone_morrell = 0.5*(Lc + Lb)` soma em vez de subtrair (superestima potência Morrell e em vazio; quebra usa Austin). `sigma_i=0.957` supõe malha $\sqrt{2}$; $J_t$ fixo. |
| **Moinho vertical (`vertical_mill`)** | `experimental` | `plant.py:103` | Bond com fator $f$ não confirmado (0,65) + Rosin-Rammler declarada; sem cinética de moagem agitada. |
| **Hidrociclones (`partition_cyclone`, `plitt_cyclone`, `plitt_species`, `cyclone_density`, baterias)** | `implementada` / `parcial` | `cyclones.py:88,147`, `classification.py:563,751`, `plant.py:268-273` | `plitt_cyclone` (SysCAD) aproxima $R_w \approx R_v$, sem densidade por espécie nem viscosidade. `plitt_species` (King `CYCL`) usa $R_f$ exato, densidade por espécie, viscosidade constante e *roping* Mular-Bhappu, mas $H$ é entrada fixa e os nomes F2/F4 são invertidos face a `plitt_cyclone`. |
| **Peneiras e Elutriador (`screen`, `ideal_screen`, `karra_screen`, `kinetic_screen`, `rogers_screen`, `elutriator`)** | `implementada` | `iron_ore.py:102`, `classification.py:107,189,364,505,838` | `KarraScreen` reproduz `0.017 rad/deg` de `KARRA.FOR`; `IdealScreen.units_in_parallel` é inerte; `Elutriator` sem *hindered settling*. |
| **Concentração gravítica (Tromp, DMC, Tambor, WOC, Jigue, Mesa, Espiral 3P, Cone Reichert, Knelson)** | `implementada` / `parcial` / `experimental` | `iron_ore.py:128`, `gravity_models.py:194-789` | `BaumJig` tem degraus de imperfeição *hardcoded* em `kg/s` absolutos (`experimental`); `DMC`/`Drum`/`WOC`/`Spiral3P` calibrados para carvão; `Knelson` ignora força G, ganga e `units_in_parallel` (inerte). |
| **Flotação (`flotation`, `flotation_cell`, `flotation_klimpel`, `flotation_king`, `flotation_lines`)** | `parcial` | `iron_ore.py:177`, `plant.py:185,277`, `flotation_magnetic.py:208,349` | `flotation` sem referência confirmada e $\tau$ fixo pela alimentação; `flotation_klimpel` implementa CSTR 1ª ordem com $R_\infty$ (não Klimpel retangular); `flotation_king` **não tem arraste hidráulico** apesar da docstring. Nenhum modela reagentes/pH/espuma. |
| **Separação magnética (`magnetic`, `wet_drum_magnetic`, `jones_whims`, `magnetic_bank`)** | `implementada` | `plant.py:174,276`, `flotation_magnetic.py:47,126` | `magnetic` é balanço declarativo; `wet_drum_magnetic` (WDM2) e `jones_whims` (JNES) não modelam campo em Tesla nem capacidade hidráulica. |
| **Desaguamento (`thickener`, `dewatering_screen`, `kynch_thickener`, `filter`)** | `implementada` | `iron_ore.py:254`, `dewatering.py:46,182,349` | `DewateringScreen.screen_width_m` é inerte; `KynchThickener` não modela compressão de leito/floculante; `VacuumFilter` é balanço declarativo sem Darcy/Ruth. |
| **Pelotamento a frio (`balling_disc`, `roller_screen`)** | `experimental` / `implementada` | `pelletizing.py:30,75` | `balling_disc` impõe Rosin-Rammler declarada independente de alimentação, umidade ou aglomerante. Queima/forno inexistente. |
| **Calibração (`calibrate_cyclone`, `fit_plitt_factors`)** | `parcial` | `calibration.py:38,91` | Apenas `PlittCyclone` e `CycloneBattery`, mínimos quadrados não ponderados em circuito aberto, 1 campanha via API, sem estimativa de incerteza/covariância. |
| **Otimização e Dimensionamento (CCDS Etapa 1)** | `experimental` | `design/*.py` | Topologia fixa de moagem fechada; potência HF independente de $W_i$ (cinética origem D); confirmação com bateria Plitt + dimensionamento de moinho Bond/Austin (1990). |
| **Método de Wegstein e Solver Modular** | `implementada` | `solver/circuit.py`, `solver/fixed_point.py` | DFS dependente de ordem + Wegstein 1D amortecido com salvaguardas sem `clip(0)`. Sem métodos multivariados (Broyden/Anderson). |
| **Reconciliação de dados (BILCO / balanço estatístico)** | `inexistente` | — | Não existe módulo de reconciliação; `measurements` não afeta cálculo. |
| **Liberação mineral (Andrews-Mika 3D)** | `inexistente` | — | `Stream` é 2D `(tamanho × espécie)`; sem transferência inter-espécies na cominuição. |
| **Termodinâmica, balanço térmico, gases, queima, hidrometalurgia** | `inexistente` | — | Sem temperatura, entalpia, pressão termodinâmica ou fase gasosa em `Stream`. |
| **Reologia / viscosidade não-newtoniana** | `inexistente` | — | Sem modelos Bingham/Herschel-Bulkley nem $\mu(C_v, \text{PSD})$. |
| **Simulação dinâmica, controle (PID/MPC) e OPC UA** | `inexistente` / `planejada` | — | Solver estritamente estacionário; OPC UA tracejado apenas em `ARCHITECTURE.md:18`. |
| **CAPEX / OPEX e desgaste de corpos moedores** | `inexistente` | — | Nenhum modelo econômico ou de desgaste implementado. |

---

## 3. Contagem Consolidada dos 55 Equipamentos por Status

- **`implementada`:** 40 equipamentos
- **`parcial`:** 11 equipamentos (`core.slurry_pump`, `grinding.ball_mill_austin`, `grinding.sag_mill`, `grinding.plitt_cyclone`, `classification.cyclone_battery`, `concentration.knelson`, `concentration.flotation`, `concentration.flotation_cell`, `concentration.flotation_lines`, `concentration.flotation_klimpel`, `concentration.flotation_king`)
- **`experimental`:** 4 equipamentos (`comminution.hpgr`, `grinding.vertical_mill`, `concentration.baum_jig`, `pelletizing.balling_disc`)
- **Total verificado:** `40 + 11 + 4 = 55` equipamentos nativos registrados em `pyproject.toml:19-74`.

*(Para detalhes individuais de cada um dos 55 `type_id`s, consultar `EQUIPMENT_CATALOG.md` e `MATHEMATICAL_EQUATIONS.md`.)*
