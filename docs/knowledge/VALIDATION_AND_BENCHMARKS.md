---
status: active
audit_date: 2026-12-20
reference_commit: 6469e7500d944b3b1507787ca72f975587e79532
package_version: 0.3.0
---

# Validação Científica, Suíte de Testes e Evidências de Execução

**Commit de referência:** `6469e7500d944b3b1507787ca72f975587e79532`  
**Data da auditoria e execução:** 2026-12-20  
**Ambiente executado:** Windows, Python `3.12.10` (`uv 0.13.9`), Node `v26.13.1`, npm `11.20.0`.

---

## 1. Fronteira Rigorosa: Verificação vs. Validação Industrial

| Nível | Estado em `6469e75` | Evidência |
|---|---|---|
| **Nível 1 — Verificação de Software** | **Alta maturidade:** balanço de massa/água `< 1e-9`–`1e-14 t/h`, tipagem `mypy --strict`, `ruff` + Bandit `S`, 425 testes Python (95% cobertura), 47 testes Vitest, smoke test do `.exe`. | Execução real em 2026-12-20; `.github/workflows/ci.yml` |
| **Nível 2 — Verificação Code-to-Code & Sintética** | **Parcial:** paridade numérica com Exemplos **10.1–10.5** de King (2001) e Cone de Reichert (`test_ch10_benchmarks.py`), e 7 critérios sintéticos do CCDS (`test_design_benchmarks.py`). Ex. **10.6** (taconita) verificado apenas qualitativamente (falta liberação Andrews-Mika). Demais modelos King têm testes de conservação/tendência. | `tests/test_ch10_benchmarks.py`, `tests/test_design_benchmarks.py`, `docs/analysis/04_auditoria_livro_king.md` |
| **Nível 3 — Validação Física Industrial** | **INEXISTENTE.** Nenhum modelo, calibração ou projeto inverso foi validado com campanhas industriais reais reconciliadas e validação *hold-out*. | `README.md:69-71`, `spreadsheet.py:106`, `docs/models/README.md:3` |

---

## 2. Resultados da Suíte Automatizada (Executada em 2026-12-20)

| Verificação | Comando Executado | Resultado | Detalhes |
|---|---|---|---|
| **Python Lint + Segurança** | `uv run --no-sync ruff check` | **PASSOU** | `All checks passed!` (inclui regras `S` / Bandit) |
| **Python Tipagem Estrita** | `uv run mypy` | **PASSOU** | `Success: no issues found in 85 source files` (`strict=true`, `pydantic.mypy`) |
| **Testes Python + Cobertura (padrão)** | `uv run pytest -q` | **PASSOU** | **425 passed, 3 deselected (`@pytest.mark.slow`)** em `206.70s`; **95% cobertura** (`5.057` instruções, `261` não cobertas) |
| **Testes Python (`@pytest.mark.slow`)** | `uv run pytest -m slow -v --no-cov` | **PASSOU** | **3 passed / 3** em `35.72s` (`test_benchmark_5_direct_ignores_seed_full_design`, `test_default_budget_meets_target_for_several_seeds`, `test_shgo_designs_with_default_budget`). Total efetivo: **428/428 passed**. Proposta de job *nightly* em `docs/audit/fase0/NIGHTLY_SLOW_TESTS_PROPOSAL.md`. |
| **Testes Frontend (Vitest)** | `npm test` (em `web/`) | **PASSOU** | **9 arquivos, 47/47 passed** em `2.36s` |
| **Lint + Formatação Frontend** | `npm run lint` (em `web/`) | **PASSOU** | `eslint . --max-warnings 0` + `prettier --check .` limpos (`14s`) |

### Destaques de Cobertura de Código (`pytest --cov=coreminer`)
- **100% de cobertura:** `api.py`, `project.py`, `sizing.py`, `stream.py`, `equipment.py`, `example.py`, `solver/circuit.py`, `solver/fixed_point.py`, `design/schema.py`, `design/search.py`, `design/mill.py`, `design/energy.py`, `design/diagnose.py`, `design/completeness.py`, `equipments/grinding.py`, `pelletizing.py`, `separation.py`, `custom.py`.
- **Menor cobertura relativa:** `desktop.py` (80%), `classification.py` (87%), `gravity_models.py` (88%), `dewatering.py` (93%), `flotation_magnetic.py` (93%), `user_models.py` (93%), `mapping.py` (94%), `template.py` (94%).

---

## 3. Evidências Reais de Simulação, Calibração e CCDS (2026-12-20)

Executadas diretamente sobre `coreminer 0.3.0` no commit `6469e7500d944b3b1507787ca72f975587e79532` (55 equipamentos registrados), reproduzíveis pelo script versionado `docs/audit/fase0/run_fase0_simulations.py` com saída registrada em `docs/audit/fase0/simulation_evidence.json`:

| Caso Representativo | Status | Tempo (ms) | Iter. Wegstein | Resíduo Global (t/h) | Entradas → Saídas Verificadas | Observações / Avisos |
|---|---|---:|---:|---:|---|---|
| **1. Balanço simples** (`mixer` + `splitter`, 2 espécies Fe/SiO₂) | `OK` | 3,28 | 0 | `0.0` | `100 t/h` sól. + `200 t/h` água → `40/60 t/h` sól. e `80/120 t/h` água; `Fe=41.94%`, `SiO2=40.0%` | Conservação exata; 0 avisos |
| **2. Classificação Plitt** (`cyclone_battery`, 4 un.) | `VERIFICAÇÃO DE ALERTAS` | 2,36 | 0 | `5.68e-14` | `300 t/h` sól. + `450 t/h` água → OF `4.46 t/h` (`1.19%` sól.), UF `295.54 t/h` (`78.46%` sól., $P_{80}=801.91\,\mu\text{m}$) | **2 alertas hidráulicos disparados corretamente:** pressão `699.9 kPa > 250 kPa` e $C_v=53.2\% > 50\%$ (*roping*). **Nota científica:** caso fora da janela hidráulica — comprova disparo de alerta e conservação numérica, **não** aprovação física/operacional. |
| **3. Moagem aberta** (`ball_mill_pbm` vs `ball_mill_austin`) | `OK` | 3,81 | 0 | `0.0` | `100 t/h` + `40 t/h` água em cada moinho → PBM $P_{80}=694.84\,\mu\text{m}$; Austin $P_{80}=242.57\,\mu\text{m}$ | Redução de granulometria e conservação exata |
| **4. Circuito fechado de moagem** (`example_project()`) | `OK` | 12,13 | 12 | `2.21e-09` | `100 t/h` sól. + `240 t/h` água → `ciclone.overflow` `100.0 t/h` sól., `240.0 t/h` água (`29.41%` sól., $P_{80}=106.67\,\mu\text{m}$) | $d_{50c}=125\,\mu\text{m}$, $d_{50,\text{ef}}=102.93\,\mu\text{m}$, $C_v$ UF `54.31%` |
| **5. Pelotamento fechado** (`pelletizing_project()`, 2 reciclos) | `OK` | 3,67 | 3 | `8.53e-14` | `100 t/h` sól. + `9.89 t/h` água → `peneira.product` `100.0 t/h` (`91.0%` sól., $P_{80}=13516.84\,\mu\text{m}$) | Retornos de grossos e finos convergidos em 3 iterações |
| **6. Minério de ferro completo** (`iron_ore_project()`, 8 blocos) | `OK` | 22,59 | 7 | `2.84e-14` | `300 t/h` sól. (`60%` hematita) + `615 t/h` água → `filtro.underflow`: `153.70 t/h`, **`Fe=68.78%`**, **`SiO2=1.61%`**, rec. Fe `84.02%` | Britagem fechada + moagem + espiral + flotação reversa + filtro; $\sum \text{saídas} = 300.00\text{ t/h}$ |
| **7. Falha de convergência intencional** (reciclo 100% fechado) | `ERROR` (esperado) | 350,75 | 1000 | `60.0` | `ConvergenceError`: *"O reciclo não convergiu (laço fechado em div → mix)..."* | Falha explícita *fail-fast*, sem mascaramento |
| **8. Calibração Plitt sintética** (`calibrate_cyclone`, bateria) | `OK` | 20,19 | — | — | Partiu de `F1..F4 = (1.4, 0.75, 1.25, 1.3)` → recuperou `(0.99999, 1.0, 0.99998, 1.0)` | RMS caiu de `1.1572%` para `5e-06%` |
| **9. CCDS Projeto inverso** (`design_grinding`, `direct`, `5×8`) | `ok` | 6888,79 | — | — | Alvo $P_{80}=150\,\mu\text{m}$ → obtido **`149.78 µm`** (`-0.1%`), CC `234.57%`, $E=10.833\text{ kWh/t}$ (Bond `6.003`), moinho `3.69 × 5.53 m` (`1083.3 kW`), 1 ciclone `100.68 kPa` | 9 notas explícitas de caráter experimental (origens D) |

---

## 4. Benchmarks de Métodos de Busca do CCDS (`docs/models/metodos_de_busca.md`)

Caso padrão: 100 t/h, $F_{80}=1000\,\mu\text{m}$, $W_i=12\text{ kWh/t}$ (Bond = `6.003 kWh/t`), alvo $P_{80}=150\,\mu\text{m} \pm 2\%$, carga circulante $\le 400\%$:

| Método | Orç. 624: Energia (kWh/t) | Orç. 624: Tempo (s) | Orç. 135: Status |
|---|---|---|---|
| `shgo` (determinístico) | **9,409** | 25,9 | Inviável (falha em orçamento curto) |
| `dual_annealing` (3 seeds) | 9,456 – 10,040 | 21,9 – 29,4 | `ok` (10,040 – 11,464) |
| `bayesian` (GP próprio, 3 seeds) | 9,649 – 9,732 | **212,0 – 239,6** | `ok` (~13 s) |
| `differential_evolution` (padrão, 3 seeds) | 9,855 – 9,917 | 26,8 – 31,5 | `ok` (~6–7 s) |
| `direct` (determinístico) | 10,806 | **18,9** | `ok` (~5,5 s) |

---

## 5. Gaps de Testes para o Futuro Benchmark Runner Científico

1. Testes `@pytest.mark.slow` (3 testes) foram executados localmente (`3/3 passed` em `35.72s`), mas ainda não rodam em workflow *nightly* automático no GitHub Actions (proposta em `docs/audit/fase0/NIGHTLY_SLOW_TESTS_PROPOSAL.md`).
2. Parte dos 31 modelos King possui apenas testes de conservação/sanidade (sem caso numérico publicado independente).
3. Faltam testes de segurança de I/O: *zip-bomb* em `mapping.py`/`template.py`, formula injection em `template.py:build_template`, confirmação explícita de `openpyxl.xml.DEFUSEDXML` no `.exe` PyInstaller e testes E2E Playwright do aplicativo React + FastAPI.
4. O Benchmark Runner futuro deve classificar explicitamente cada modelo em `tier-1-verification`, `tier-2-code-to-code` e `tier-3-industrial-holdout`.
