---
status: active
audit_date: 2026-12-20
reference_commit: 6469e7500d944b3b1507787ca72f975587e79532
package_version: 0.3.0
---

# Modelo de Dados do CoreMiner-Sim

**Commit de referência:** `6469e7500d944b3b1507787ca72f975587e79532`  
**Data da auditoria:** 2026-12-20  
**Evidências utilizadas:** `src/coreminer/sizing.py`, `src/coreminer/stream.py`, `src/coreminer/equipment.py`, `src/coreminer/project.py`, `src/coreminer/design/schema.py`, `src/coreminer/mapping.py`, `src/coreminer/template.py`.

---

## 1. Entidades do Núcleo Numérico (Imutáveis)

### 1.1 `SizeGrid` (`src/coreminer/sizing.py:13-63`)
- `@dataclass(frozen=True)` com `apertures_um: tuple[float, ...]`.
- **Invariantes:** `len >= 2`, todos finitos, `> 0`, estritamente decrescentes (`a[0] > a[1] > ... > a[n-1]`).
- **Classes:** `n_classes = len(apertures_um) + 1`.
  - Classe `0`: retido na maior abertura (`> a[0]`).
  - Classe `i` (`1..n-1`): entre `a[i-1]` e `a[i]`.
  - Classe `n`: fundo passante na menor abertura (`< a[n-1]`).
- **Tamanhos representativos (`representative_um`):** média geométrica dos limites; topo extrapola $a_{\text{top}} = a_0^2/a_1$ e fundo $a_{\text{bot}} = a_{n-1}^2/a_{n-2}$.
- **Curva passante e percentis:** `cumulative_passing` soma do fino para o grosso (`np.cumsum(m[::-1])[::-1][1:] / m.sum()`); `size_at_passing(by_size, 0.8)` interpola em $\ln(d)$ **sem extrapolação** (retorna `None` se $P_{80}$ cair fora das aberturas).

### 1.2 `Species` (`src/coreminer/stream.py:15-22`)
- `@dataclass(frozen=True)`: `id: str` e `density_t_m3: float` (finita, `> 0`).
- **Importante:** o núcleo físico não carrega composição química. `fe_percent` e `sio2_percent` existem somente em `SpeciesSpec` (`project.py:36-37`) para pós-processamento de relatórios.

### 1.3 `Stream` (`src/coreminer/stream.py:25-83`)
- `@dataclass(frozen=True, eq=False)`:
  - `grid: SizeGrid`
  - `species: tuple[Species, ...]` (sem IDs duplicados)
  - `solids_tph: NDArray[np.float64]` com shape `(n_classes, n_species)`, finitos, `>= 0`, `writeable=False`
  - `water_tph: float` (finito, `>= 0`; densidade da água `WATER_DENSITY_T_M3 = 1.0`)
- **Propriedades derivadas:**
  - `solids_total_tph: float`
  - `solids_by_size_tph: NDArray[np.float64]` (shape `(n_classes,)`)
  - `solids_by_species_tph: NDArray[np.float64]` (shape `(n_species,)`)
  - `solids_density_t_m3: float | None` (média harmônica ponderada por massa: $\sum m_j / \sum (m_j/\rho_j)$)
  - `pulp_density_t_m3: float | None` (volumes aditivos: $(M_s + W)/(V_s + W/\rho_w)$)
  - `solids_mass_fraction: float | None` ($M_s / (M_s + W)$)
- **Lacuna:** `pulp_m3h` (vazão volumétrica de polpa) não é propriedade pública de `Stream` nem campo de `StreamResult`.

### 1.4 `Equipment` e `EquipmentParams` (`src/coreminer/equipment.py:16-87`)
- `EquipmentParams`: Pydantic `BaseModel` com `ConfigDict(frozen=True, extra="forbid", allow_inf_nan=False)`.
- Todo campo de `Params` **deve** declarar `description` e `json_schema_extra={"unit": "..."}` — caso contrário `installed_types()` rejeita o equipamento na carga (`equipment.py:82-85`).
- Contrato da classe `Equipment`: `type_id`, `version`, `name`, `inputs`, `outputs`, `Params`, `_calculate(inputs)`, `example_params(n_classes)`, `indicators(inputs)`, `warnings(inputs)`.

---

## 2. Contrato de Projeto JSON (`src/coreminer/project.py`)

Todos os modelos de `project.py` herdam de `_Model` (`extra="forbid"`, `allow_inf_nan=False`).

```json
{
  "format_version": 1,
  "name": "Nome do projeto",
  "apertures_um": [1000.0, 500.0, 250.0, 125.0, 63.0],
  "species": [
    {"id": "hematita", "density_t_m3": 5.26, "fe_percent": 69.9, "sio2_percent": 0.0}
  ],
  "units": [
    {
      "id": "moinho",
      "type": "grinding.ball_mill_pbm",
      "params": {},
      "position": {"x": 260, "y": 0},
      "appearance": {"icon": "", "color": "", "flipped": false},
      "model_version": "1",
      "model_sha256": null
    }
  ],
  "connections": [
    {"source": {"unit": "misturador", "port": "product"}, "target": {"unit": "moinho", "port": "feed"}}
  ],
  "feeds": [
    {"target": {"unit": "misturador", "port": "first"}, "solids_tph": [[20.0], [25.0], [20.0], [15.0], [12.0], [8.0]], "water_tph": 40.0}
  ],
  "measurements": [
    {"source": {"unit": "ciclone", "port": "underflow"}, "passing_percent": [99.0, 90.0, 65.0, 30.0, 10.0]}
  ]
}
```

### Limites Estruturais Validados no Schema (`project.py:82-91`)
- `format_version`: `Literal[1]` (`SUPPORTED_FORMAT_VERSION = 1`)
- `apertures_um`: até `100` aberturas
- `species`: `1` a `50` espécies (`fe_percent`/`sio2_percent` opcionais em `[0, 100]`)
- `units`: até `500` equipamentos
- `connections`: até `2000` conexões
- `feeds`: até `500` alimentações (`water_tph >= 0`)
- `measurements`: até `500` curvas medidas (`passing_percent` em `[0, 100]`, até `100` valores; não afetam a simulação, usadas em gráficos e calibração Plitt)

### `SimulationResult` (`project.py:93-118`)
Retorna `streams: list[StreamResult]`, `feeds: list[StreamResult]`, `iterations`, `residual_history`, `global_residual_tph`, `unit_residual_tph`, `warnings`, `unit_indicators` e `example_units`.
- Cada `StreamResult` traz `source`, `is_product`, `solids_tph`, `water_tph`, `solids_percent`, `pulp_density_t_m3`, `p80_um`, `passing_percent`, `solids_by_species_tph`, `fe_percent`, `sio2_percent`, `fe_recovery_percent`.

---

## 3. Contratos de Projeto Inverso (`design/schema.py`) e Importação (`mapping.py`, `template.py`)

- **`DesignRequest` (`src/coreminer/design/schema.py:41-106`):** `apertures_um` (≤ 100), `species` (1–50), `feed_solids_tph`, `feed_solids_percent` `(0, 100)`, `bond_wi_kwh_t: Sourced[float]` (origem `A|B|C|D|E`, `0 < Wi <= 100`), `target_p80_um`, `p80_tolerance` (padrão `0.02`), `max_mill_power_kw`, `seed` (`>= 0`), `search_method` (`differential_evolution|direct|shgo|dual_annealing|bayesian`), `max_confirm_simulations` (`1..10000`, padrão `120`), `max_circulating_load_percent` (`(0, 2000]`, padrão `400%`).
- **`DesignResult` (`schema.py:126-140`):** `status` (`ok|no_grinding_needed|infeasible`), `mill`, `cyclones`, `project` (pronto para abrir/simular), KPIs (`achieved_p80_um`, `circulating_load_percent`, `cyclone_feed_solids_percent`, `specific_energy_kwh_t`, `bond_check_kwh_t`), `diagnosis`, `missing_data`, `experimental`, `search`.
- **`SheetView` & `Mapping` (`src/coreminer/mapping.py`):** preview `25 × 30` células de `.xlsx` + mapeamento determinístico (`sheet`, `first_row`, `target`, `columns`, `kind: "tph"|"percent"`, `total_tph`, `water_tph`, `fine_first`) → `ImportPreview` (com `changes`, `warnings`, `errors` endereçados como `Aba!C7`).
