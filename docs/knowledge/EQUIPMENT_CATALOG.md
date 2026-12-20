---
status: active
audit_date: 2026-12-20
reference_commit: 6469e7500d944b3b1507787ca72f975587e79532
package_version: 0.3.0
---

# Catálogo Completo dos 55 Equipamentos Nativos + Modelos do Usuário

**Commit de referência:** `6469e7500d944b3b1507787ca72f975587e79532`  
**Data da auditoria:** 2026-12-20  
**Evidências utilizadas:** `pyproject.toml:19-74`, `src/coreminer/equipments/*.py`, `src/coreminer/user_models.py`, execução de `load_equipment_types()` (55 tipos nativos).

---

## 1. Básicos (3)

| # | `type_id` | Classe (`arquivo:linha`) | Entradas | Saídas | Status | Notas / Origem |
|---|---|---|---|---|---|---|
| 1 | `core.mixer` | `Mixer` (`basic.py:25`) | `first`, `second`, `input_3..input_6` (2–6) | `product` | `implementada` | Soma ideal; portas variáveis (`n_inputs`) |
| 2 | `core.splitter` | `Splitter` (`basic.py:50`) | `feed` | `first`, `second` | `implementada` | Divisão isocinética (`fraction_to_first`) |
| 3 | `core.slurry_pump` | `SlurryPump` (`basic.py:97`) | `feed` | `product` | `parcial` | King `PUMP`; conserva água (só sugere diluição); potência no eixo |

## 2. Britagem e HPGR (6)

| # | `type_id` | Classe (`arquivo:linha`) | Entradas | Saídas | Status | Notas / Origem |
|---|---|---|---|---|---|---|
| 4 | `comminution.whiten_crusher` | `Crusher` (`iron_ore.py:57`) | `feed` | `product` | `implementada` | Whiten + quebra Reid-Stewart (SysCAD/MetDynamics) |
| 5 | `comminution.cone_crusher` | `CssConeCrusher` (`comminution.py:705`) | `feed` | `product` | `implementada` | King `CRSH`/`SHHD` (`standard`/`short_head`) + potência Bond |
| 6 | `comminution.jaw_crusher` | `JawCrusher` (`comminution.py:785`) | `feed` | `product` | `implementada` | King `JAW1` (Nordberg empírico) + potência Bond |
| 7 | `comminution.gyratory_crusher` | `GyratoryCrusher` (`comminution.py:843`) | `feed` | `product` | `implementada` | King `GYRA` (Nordberg empírico) + potência Bond |
| 8 | `comminution.hpgr` | `Hpgr` (`plant.py:35`) | `feed` | `product` | `experimental` | 2 Whiten (centro/bordas) + capacidade Pamparana (2022) |
| 9 | `comminution.hpgr_two_zone` | `TwoZoneHpgr` (`comminution.py:916`) | `feed` | `product` | `implementada` | King `HPGR` (pré-britagem + compressão de leito; sem efeito axial) |

## 3. Moagem (6)

| # | `type_id` | Classe (`arquivo:linha`) | Entradas | Saídas | Status | Notas / Origem |
|---|---|---|---|---|---|---|
| 10 | `grinding.ball_mill_pbm` | `BallMill` (`grinding.py:41`) | `feed` | `product` | `implementada` | PBM 1-CSTR com matrizes `selection_per_h` e `breakage` diretas |
| 11 | `grinding.ball_mill_hf` | `HerbstFuerstenauMill` (`comminution.py:104`) | `feed` | `product` | `implementada` | King `HFMI` (1-CSTR energético); usado no CCDS Etapa 1 |
| 12 | `grinding.ball_mill_austin` | `AustinBallMill` (`comminution.py:194`) | `feed` | `product` | `parcial` | King `GMIL` (3 CSTRs + grelha; *overfilling* 105,5 kg/s; sem liberação) |
| 13 | `grinding.rod_mill` | `RodMill` (`comminution.py:316`) | `feed` | `product` | `implementada` | King `RODM` (escoamento pistão via `expm`) |
| 14 | `grinding.sag_mill` | `SagMill` (`comminution.py:408`) | `feed` | `product` | `parcial` | King `SAGM` (Austin+Tavares-King+JKMRC; **bug `cone_morrell` L468**) |
| 15 | `grinding.vertical_mill` | `VerticalMill` (`plant.py:103`) | `feed` | `product` | `experimental` | Bond com fator $f$ não confirmado + Rosin-Rammler declarada |

## 4. Classificação, Ciclones e Peneiras (10)

| # | `type_id` | Classe (`arquivo:linha`) | Entradas | Saídas | Status | Notas / Origem |
|---|---|---|---|---|---|---|
| 16 | `grinding.partition_cyclone` | `PartitionCyclone` (`cyclones.py:88`) | `feed` | `overflow`, `underflow` | `implementada` | Curva R-R corrigida; usado na busca rápida do CCDS |
| 17 | `grinding.plitt_cyclone` | `PlittCyclone` (`cyclones.py:147`, v2) | `feed` | `overflow`, `underflow` | `parcial` | Plitt SysCAD (`cm`, $R_w \approx R_v$); suporta `calibrate_cyclone` |
| 18 | `classification.plitt_species` | `SpeciesPlittCyclone` (`classification.py:563`) | `feed` | `overflow`, `underflow` | `implementada` | King `CYCL` (`m`, $R_f$ exato, densidade por espécie, viscosidade, Mular-Bhappu) |
| 19 | `classification.cyclone_density` | `DensityClassifier` (`classification.py:751`) | `feed` | `overflow`, `underflow` | `implementada` | King `CYCA` (Lynch/R-R/Logística com efeito de densidade) |
| 20 | `classification.elutriator` | `Elutriator` (`classification.py:838`) | `feed` | `underflow`, `overflow` | `implementada` | King `ELUT` (Concha-Almendra 1979; sem *hindered settling*) |
| 21 | `classification.screen` | `VibratingScreen` (`iron_ore.py:102`) | `feed` | `oversize`, `undersize` | `implementada` | Curva exponencial com desvio de água |
| 22 | `classification.ideal_screen` | `IdealScreen` (`classification.py:107`) | `feed` | `oversize`, `undersize` | `implementada` | King `SCRN` (`units_in_parallel` inerte) |
| 23 | `classification.karra_screen` | `KarraScreen` (`classification.py:189`) | `feed` | `oversize`, `undersize` | `implementada` | King `SCR2` (Karra 1978, `AUF` e aviso de sobrecarga) |
| 24 | `classification.kinetic_screen` | `KineticScreen` (`classification.py:364`) | `feed` | `oversize`, `undersize` | `implementada` | King `KSCN` (região congestionada + separada + adesão) |
| 25 | `classification.rogers_screen` | `RogersScreen` (`classification.py:505`) | `feed` | `oversize`, `undersize` | `implementada` | King `SCR1` (Rogers 1982) |

## 5. Concentração Gravítica (9)

| # | `type_id` | Classe (`arquivo:linha`) | Entradas | Saídas | Status | Notas / Origem |
|---|---|---|---|---|---|---|
| 26 | `concentration.gravity` | `GravitySeparator` (`iron_ore.py:128`) | `feed` | `concentrate`, `tailings` | `implementada` | Tromp logística por densidade ($\rho_{50}, E_p$) |
| 27 | `concentration.dense_medium_cyclone` | `DenseMediumCyclone` (`gravity_models.py:194`) | `feed` | `floats`, `sinks` | `implementada` | King `DMCY` (Gottfried-Jacobsen / cutpoint_shift) |
| 28 | `concentration.dense_medium_drum` | `DenseMediumDrum` (`gravity_models.py:251`) | `feed` | `floats`, `sinks` | `implementada` | King `DRUM` (água no *sinks* 4/6 fixa) |
| 29 | `concentration.water_only_cyclone` | `WaterOnlyCyclone` (`gravity_models.py:305`) | `feed` | `floats`, `sinks` | `implementada` | King `WOCY` (1 ou 2 estágios) |
| 30 | `concentration.baum_jig` | `BaumJig` (`gravity_models.py:361`) | `feed` | `floats`, `sinks` | `experimental` | King `BAUJ` (degraus de imperfeição em `kg/s` absolutos) |
| 31 | `concentration.shaking_table` | `ShakingTable` (`gravity_models.py:416`) | `feed` | `concentrate`, `tailings` | `implementada` | King `SHAK` (USBM RI 6239) |
| 32 | `concentration.spiral_3p` | `ThreeProductSpiral` (`gravity_models.py:477`) | `feed` | `concentrate`, `middlings`, `tailings` | `implementada` | King `SPIR` (King-Juckes-Stirling 1992; faixa original de carvão) |
| 33 | `concentration.reichert_cone` | `ReichertCone` (`gravity_models.py:594`) | `feed` | `concentrate`, `middlings`, `tailings` | `implementada` | King `CONE` (`BinStratify`/`N_Stratify`, 9 configurações de pilha) |
| 34 | `concentration.knelson` | `KnelsonConcentrator` (`gravity_models.py:736`) | `feed` | `concentrate`, `tailings` | `parcial` | King `KNEL` (só 2 espécies mais densas; `units_in_parallel` inerte) |

## 6. Flotação, Magnética e Separação Declarativa (8)

| # | `type_id` | Classe (`arquivo:linha`) | Entradas | Saídas | Status | Notas / Origem |
|---|---|---|---|---|---|---|
| 35 | `beneficiation.species_split` | `SpeciesSplit` (`separation.py:24`) | `feed` | `concentrate`, `tailings` | `implementada` | Recuperação declarada por espécie |
| 36 | `concentration.magnetic` | `MagneticSeparator` (`plant.py:174`) | `feed` | `concentrate`, `tailings` | `implementada` | Subclasse declarativa de `SpeciesSplit` |
| 37 | `concentration.wet_drum_magnetic` | `WetDrumMagnetic` (`flotation_magnetic.py:47`) | `feed` | `concentrate`, `tailings` | `implementada` | King `WDM2` (LIMS por grau magnético e bypass de tamanho) |
| 38 | `concentration.jones_whims` | `JonesWhims` (`flotation_magnetic.py:126`) | `feed` | `concentrate`, `middlings`, `tailings` | `implementada` | King `JNES` (2 cortes de estratificação por susceptibilidade) |
| 39 | `concentration.flotation` | `FlotationBank` (`iron_ore.py:177`) | `feed` | `froth`, `tails` | `parcial` | 1ª ordem $N$ CSTR + arraste; avisos $P_{80}>212\mu\text{m}$ e % sólidos |
| 40 | `concentration.flotation_cell` | `FlotationCell` (`plant.py:185`) | `feed` | `froth`, `tails` | `parcial` | Subclasse de `FlotationBank` (`cells=1` exemplo) |
| 41 | `concentration.flotation_klimpel` | `KlimpelFlotation` (`flotation_magnetic.py:208`) | `feed` | `froth`, `tails` | `parcial` | King `MKLIM` (CSTR 1ª ordem com $R_\infty$ e Newton em $\theta$) |
| 42 | `concentration.flotation_king` | `KingFlotation` (`flotation_magnetic.py:349`) | `feed` | `froth`, `tails` | `parcial` | King `FLTK` (bolhas, `PHID`, carga de bolhas; **sem arraste hidráulico**) |

## 7. Desaguamento (4)

| # | `type_id` | Classe (`arquivo:linha`) | Entradas | Saídas | Status | Notas / Origem |
|---|---|---|---|---|---|---|
| 43 | `dewatering.thickener` | `Thickener` (`iron_ore.py:254`) | `feed` | `underflow`, `overflow` | `implementada` | Balanço com recuperação e % sólidos alvo |
| 44 | `dewatering.dewatering_screen` | `DewateringScreen` (`dewatering.py:46`) | `feed` | `oversize`, `undersize` | `implementada` | King `DWSC` (Ng 1986/1990; `screen_width_m` inerte) |
| 45 | `dewatering.kynch_thickener` | `KynchThickener` (`dewatering.py:182`) | `feed` | `underflow`, `overflow` | `implementada` | King `KYNC` (Wilhelm-Naide + aviso de sobrecarga $\Psi_f>\Psi_{\max}$) |
| 46 | `dewatering.filter` | `VacuumFilter` (`dewatering.py:349`) | `feed` | `cake`, `filtrate` | `implementada` | King `FILT` (balanço declarativo; limita água silenciosamente) |

## 8. Pelotamento (2)

| # | `type_id` | Classe (`arquivo:linha`) | Entradas | Saídas | Status | Notas / Origem |
|---|---|---|---|---|---|---|
| 47 | `pelletizing.balling_disc` | `BallingDisc` (`pelletizing.py:30`) | `feed` | `green_balls` | `experimental` | Distribuição Rosin-Rammler declarada (sem crescimento/umidade) |
| 48 | `pelletizing.roller_screen` | `RollerScreen` (`pelletizing.py:75`) | `feed` | `oversize`, `product`, `undersize` | `implementada` | Dois cortes exponenciais em série; umidade igual nas 3 saídas |

## 9. Blocos em Paralelo (`plant.py`, 6)

| # | `type_id` | Classe (`plant.py:linha`) | Base | `count` exemplo | Status |
|---|---|---|---|---|---|
| 49 | `classification.cyclone_battery` | `CycloneBattery` (`:268`) | `PlittCyclone` (v2) | 6 | `parcial` (calibrável e usado no CCDS) |
| 50 | `classification.partition_battery` | `PartitionCycloneBattery` (`:271`) | `PartitionCyclone` (v1) | 6 | `implementada` |
| 51 | `classification.screen_bank` | `ScreenBank` (`:274`) | `VibratingScreen` (v1) | 2 | `implementada` |
| 52 | `concentration.spiral_bank` | `SpiralBank` (`:275`) | `GravitySeparator` (v1) | 40 | `implementada` |
| 53 | `concentration.magnetic_bank` | `MagneticBank` (`:276`) | `MagneticSeparator` (v1) | 4 | `implementada` |
| 54 | `concentration.flotation_lines` | `FlotationLines` (`:277`) | `FlotationBank` (v1) | 2 | `parcial` |

## 10. Personalizado (1) e Modelos do Usuário (`usuario.*`)

| # | `type_id` | Classe (`arquivo:linha`) | Entradas | Saídas | Status | Notas |
|---|---|---|---|---|---|---|
| 55 | `custom.separator` | `CustomSeparator` (`custom.py:46`) | `feed` | 1–8 nomes dinâmicos | `implementada` | Recuperações declaradas por saída; valida soma = 1 |
| — | `usuario.<stem>` | `UserModel` (`user_models.py:84`) | `ENTRADAS` (def `["feed"]`) | `SAIDAS` | `implementada` (desktop local) | Carrega `.py` da pasta `modelos/` via `exec()`; checa balanço e SHA-256; **proibido em nuvem/MCP multi-tenant** |
