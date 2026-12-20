---
status: active
audit_date: 2026-12-20
reference_commit: 6469e7500d944b3b1507787ca72f975587e79532
package_version: 0.3.0
---

# Unidades, Convenções Científicas e Origem de Dados

**Commit de referência:** `6469e7500d944b3b1507787ca72f975587e79532`  
**Data da auditoria:** 2026-12-20  
**Evidências utilizadas:** `ARCHITECTURE.md:182-195`, `src/coreminer/sizing.py`, `src/coreminer/stream.py`, `src/coreminer/design/schema.py`, `src/coreminer/equipments/*.py`, `web/src/size.ts`, `web/src/help.ts`.

---

## 1. Sistema de Unidades Padrão

Toda variável física com dimensão leva a unidade explícita no nome do identificador Python e no metadado `json_schema_extra={"unit": "..."}` de `EquipmentParams`:

| Grandeza | Unidade no Núcleo / JSON | Sufixo Padrão | Observações e Exceções |
|---|---|---|---|
| Vazão mássica de sólidos / água | `t/h` (tonelada métrica por hora) | `_tph` | Base seca para sólidos; água pura em `water_tph` |
| Aberturas de peneira e $P_{80}/F_{80}/d_{50c}$ | `µm` (micrômetro) | `_um` | **Sempre gravadas em `µm` no JSON.** Apenas na UI/planilha de projetos com `pelletizing.*`, exibidas em `cm` (`web/src/size.ts`) |
| Densidade de sólidos / polpa | `t/m³` (= `g/cm³`) | `_t_m3` | Água fixada em `WATER_DENSITY_T_M3 = 1.0 t/m³` |
| Frações adimensionais (split, bypass, $R_w$, $C_v$ fração) | `-` (`0..1`) | sem sufixo ou `_fraction` | Ex.: `water_to_underflow` em `[0, 1)`; atenção a percentuais explícitos (`_percent` / `_pct`, `0..100`) |
| Pressão (Plitt / bateria) | `kPa` | `_kpa` | Altura manométrica em `m` (`head_m`) em `SpeciesPlittCyclone` e `SlurryPump` |
| Dimensões geométricas de ciclones Plitt originais | `cm` | `_cm` | `PlittCyclone` e `CycloneBattery` usam `cm`; **atenção:** `SpeciesPlittCyclone` (King `CYCL`) usa `m` (`cyclone_m`) + razões adimensionais |
| Dimensões de moinhos, britadores, peneiras Karra/Kinetic, HPGR | `m` ou `mm` (conforme parâmetro) | `_m` / `_mm` | Sempre verificar `Params` do equipamento (`css_m` em m, `aperture_mm` em mm, `gap_mm` em mm) |
| Potência e energia específica | `kW` e `kWh/t` | `_kw`, `_kwh_t` | Índice de trabalho de Bond `bond_wi_kwh_t` / `work_index_kwh_t` em `kWh/t` |
| Tempo de residência / taxas cinéticas | `h` ou `min` (conforme modelo) | `_h`, `_min`, `_per_h`, `_per_min`, `_per_s` | `BallMill` PBM usa `h` (`1/h`); `AustinBallMill`, `RodMill`, `FlotationBank` usam `min` (`1/min`); `KineticScreen` usa `s` (`1/s`) |
| Viscosidade dinâmica | `Pa·s` | `_pa_s` | Padrão água: `0.001 Pa·s` (`1 cP`) |
| Constante de estratificação (`ReichertCone`, `JonesWhims`) | `m³/kg` | `stratification_alpha` | Campo magnético em Tesla (T) **não** é modelado em `WetDrumMagnetic` nem `JonesWhims` (`susceptibility_by_species` é adimensional) |

> **Atenção crítica a conversões de unidades em agentes de IA:** jamais assumir que todos os equipamentos usam a mesma unidade de comprimento ou tempo. Consultar sempre `Params.model_json_schema()` ou `EQUIPMENT_CATALOG.md` antes de montar payloads.

---

## 2. Convenção Granulométrica (`SizeGrid`)

1. `apertures_um` é uma sequência **estritamente decrescente** de $n \ge 2$ aberturas em `µm`, gerando **$n + 1$ classes**:
   - Índice `0`: retido na maior abertura (`> a[0]`).
   - Índice `i` ($1 \le i \le n-1$): retido em `a[i]` e passante em `a[i-1]`.
   - Índice `n`: fundo passante na menor abertura (`< a[n-1]`).
2. **Tamanho representativo $d_i$:** média geométrica dos limites da classe. Nos extremos (topo e fundo), extrapola-se repetindo a razão geométrica das duas aberturas vizinhas ($a_{\text{top}} = a_0^2/a_1$, $a_{\text{bot}} = a_{n-1}^2/a_{n-2}$). Trata-se de uma **convenção numérica**, não de uma medição física.
3. **Passante acumulada e $P_{80}$:** calculados exatamente nas aberturas `apertures_um`, com interpolação linear em $\ln(d)$ e **sem extrapolação** (se o $P_{80}$ estiver acima da maior abertura ou abaixo da menor, o valor é `None`).

---

## 3. Convenção de Polpa, Pelotas e Química

- **Polpa:** volumes aditivos ideais ($V_{\text{polpa}} = \sum m_j/\rho_j + W/1.0$); `% sólidos` em base mássica úmida ($100 \cdot M_s / (M_s + W)$).
- **Pelotas (`pelletizing.*`):** `% sólidos` equivale a $100 - \text{umidade base úmida}$; `pulp_density_t_m3` **ignora a porosidade interna das pelotas** e não representa densidade aparente nem densidade de leito.
- **Química (`fe_percent`, `sio2_percent`):** atributos de `SpeciesSpec` usados **exclusivamente** para cálculo ponderado nos relatórios de saída (`_add_grades`). Só são reportados se **todas** as espécies do projeto informarem aquele elemento. Não afetam a física de nenhum equipamento.

---

## 4. Taxonomia de Origem de Dados (Classes A–E do CCDS)

Adotada em `src/coreminer/design/schema.py:12-13` e obrigatória em qualquer raciocínio de engenharia ou saída de agente de IA:

| Classe | Significado | Exemplo no CoreMiner-Sim |
|---|---|---|
| **A** | Dado medido diretamente em ensaio ou planta | Curva granulométrica de laboratório, ensaio de Bond do minério do cliente |
| **B** | Dado de minério/operação comparável | $W_i$ de corpo mineral vizinho com litologia semelhante |
| **C** | Correlação ou dado de literatura publicada | Equação de potência Bond/Austin (1990, Eq. 6), parâmetros King Cap. 10 |
| **D** | Hipótese de engenharia / valor demonstrativo padrão | Cinética exemplo do `HerbstFuerstenauMill`, $L/D=1.5$, $J=0.35$, carga circulante máx. `400%` |
| **E** | Desconhecido / não informado | Parâmetro ausente que impede dimensionamento definitivo |

**Regra de transparência científica:** toda saída gerada com entradas de origem `D` ou `E`, ou com equipamentos presentes em `SimulationResult.example_units`, deve ser explicitamente rotulada como **preliminar / não calibrada / não validada em planta**.

---

## 5. Convenções de Idioma e Identidade Visual

- **Código e identificadores:** inglês (`solids_tph`, `d50c_um`, `solve_circuit`).
- **Interface, documentação, mensagens de erro e avisos ao usuário:** português brasileiro (com trilhas educativas em PT, EN e ES via `CM_LANG`).
- **Identidade visual oficial (tokens de marca em `coreminer-launch/`):**
  - Petróleo (fundo principal): `#0B2535` | Verde Mineral (resultado/processo): `#008C83` | Cobre (acento/CTA): `#D97732` | Aço: `#607482` | Grafite: `#18232C`.
  - Tipografia oficial de marca/mídia: **Inter** (SIL OFL 1.1) + monoespaçada para números/código.
  - Slogan oficial: *"Da ideia ao fluxograma. Do fluxograma à simulação."*
  - *(Nota: a UI atual em `web/src/tokens.css` usa dark neutro `#1e2022` / `#4c9be0` e a Central de Ajuda usa light editorial `#fff` / `#12313f`; qualquer futura unificação deve preservar a identidade oficial e contraste WCAG AA.)*
