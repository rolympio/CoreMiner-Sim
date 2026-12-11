# Biblioteca de Modelos R. P. King (2001) / MODSIM

Fonte: R. P. King, *Modeling and Simulation of Mineral Processing Systems* (Butterworth-Heinemann, 2001) e código-fonte Fortran oficial do MODSIM ([`schneiderclaudio/ModSIm`](https://github.com/schneiderclaudio/ModSIm)) — **conferida** e verificada contra os Exemplos 10.1–10.6 em `tests/test_modsim_benchmarks.py` (ver relatório quantitativo em [docs/analysis/04_auditoria_livro_king_modsim.md](../analysis/04_auditoria_livro_king_modsim.md)).

## Peneiramento e Classificação (`modsim_classification.py`, Cap. 4)

| `type_id` | Sub-rotina MODSIM | Descrição resumida |
|---|---|---|
| `classification.ideal_screen` | `SCRN` | Peneira ideal por eficiência e interpolação log-linear na classe de corte |
| `classification.karra_screen` | `SCR2` | Peneira vibratória de Karra (1978) com fatores $A$–$F$, $G$, $G_c$ e fator de utilização de área (`AUF`) |
| `classification.kinetic_screen` | `KSCN` | Peneira cinética de King (§4.3) com regiões congestionada ($L_c$) e separada |
| `classification.rogers_screen` | `SCR1` | Peneira úmida / *sieve bend* de Rogers (1982) |
| `classification.plitt_modsim` | `CYCL` | Hidrociclone Plitt (1976) em SI com $d_{50,j}$ dependente da densidade, viscosidade, $R_f$ exato e critério de *roping* Mular-Bhappu |
| `classification.cyclone_density` | `CYCA` | Classificador empírico com $d_{50}(\rho) = d_{50}[(\rho_{\text{ref}}-1)/(\rho-1)]^\alpha$ (Lynch, Rosin-Rammler ou Logístico) |
| `classification.elutriator` | `ELUT` | Elutriador hidráulico baseado em velocidade terminal de Concha-Almendra (`SETVEL`/`SETVELN`) |

## Cominuição (`modsim_comminution.py`, Cap. 5)

| `type_id` | Sub-rotina MODSIM | Descrição resumida |
|---|---|---|
| `grinding.ball_mill_hf` | `HFMI` | Moinho de bolas energético de Herbst-Fuerstenau acoplado à potência líquida e vazão |
| `grinding.ball_mill_austin` | `GMIL` | Moinho de bolas Austin com 3 CSTRs em série (0,0137 / 0,2123 / 0,7740), *overfilling* e pós-classificação na grelha |
| `grinding.rod_mill` | `RODM` | Moinho de barras em escoamento pistão com perfil longitudinal de velocidade dependente do tamanho |
| `grinding.sag_mill` | `SAGM` | Moinho SAG/AG Hoyer-Austin-King (bolas + *pebbles*, auto-quebra Tavares-King, JKMRC $t_{10}$, atrição e potências Morrell/Austin) |
| `comminution.cone_crusher` | `CRSH` / `SHHD` | Britador cônico padrão e *short-head* (Whiten/Karra) parametrizado por CSS |
| `comminution.jaw_crusher` | `JAW1` | Britador de mandíbulas com curva padrão Nordberg e ajuste de cruzamento com a alimentação |
| `comminution.gyratory_crusher` | `GYRA` | Britador giratório com curva padrão Nordberg e ajuste de cruzamento com a alimentação |
| `comminution.hpgr_modsim` | `HPGR` | Prensa de rolos de duas zonas (*nipping* + compressão de leito) acoplada à pressão específica e escala de diâmetro |

## Separação Sólido-Líquido (`modsim_dewatering.py`, Cap. 6)

| `type_id` | Sub-rotina MODSIM | Descrição resumida |
|---|---|---|
| `dewatering.dewatering_screen` | `DWSC` | Peneira desaguadora vibratória de K. L. Ng (1990) |
| `dewatering.kynch_thickener` | `KYNC` | Espessador contínuo de Kynch com equação estendida de Wilhelm-Naide, ponto de inflexão, concentração conjugada e cálculo de sobrecarga |
| `dewatering.filter` | `FILT` | Filtro a vácuo/prensa por % de sólidos na torta |

## Separação Gravítica (`modsim_gravity.py`, Cap. 7)

| `type_id` | Sub-rotina MODSIM | Descrição resumida |
|---|---|---|
| `concentration.dense_medium_cyclone` | `DMCY` | Ciclone de meio denso (Gottfried-Jacobsen e King-Juckes) |
| `concentration.dense_medium_drum` | `DRUM` | Tambor de meio denso (Gottfried-Jacobsen) |
| `concentration.water_only_cyclone` | `WOCY` | Ciclone somente água de 1 ou 2 estágios (Gottfried-Jacobsen / Hornsby) |
| `concentration.baum_jig` | `BAUJ` | Jigue Baum com imperfeição dependente da vazão |
| `concentration.shaking_table` | `SHAK` | Mesa concentradora (USBM RI 6239 / Gottfried-Jacobsen) |
| `concentration.spiral_modsim` | `SPIR` | Espiral concentradora de 3 produtos King-Juckes-Stirling (1992) |
| `concentration.reichert_cone` | `CONE` | Cone de Reichert por estratificação binária e multicomponente (`SV` a `3DSVSV`) |
| `concentration.knelson` | `KNEL` | Concentrador centrífugo Knelson (Laplante) |

## Separação Magnética, Flotação e Auxiliares (`modsim_separation.py`, `basic.py`, Caps. 8–9)

| `type_id` | Sub-rotina MODSIM | Descrição resumida |
|---|---|---|
| `concentration.wet_drum_magnetic` | `WDM2` | Tambor magnético úmido LIMS com curva Rosin-Rammler por teor magnético e bypass dependente do tamanho |
| `concentration.jones_whims` | `JNES` | Separador magnético úmido de alta intensidade Jones WHIMS (3 produtos por estratificação) |
| `concentration.flotation_klimpel` | `KLIM` | Flotação célula-a-célula de Klimpel com tempo de residência resolvido por Newton-Raphson |
| `concentration.flotation_king` | `FLTK` | Flotação cinética distribuída de R. P. King (1972) com carga de bolhas, aeração e função de tamanho `PHID` |
| `core.slurry_pump` | `PUMP` | Bomba de polpa conservativa com potência hidráulica/eixo e cálculo da água de diluição sugerida |
