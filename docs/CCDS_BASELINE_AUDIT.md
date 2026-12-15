# CCDS: auditoria de base

Commit de referência: `c9b92be` (main, "Merge pull request #44 from rolympio/docs/aula-08-exercicio"). Branch de trabalho: `feature/circuit-design-studio`. Data: 2026-12-14.

## Resultados da linha de base

| Verificação | Comando | Resultado |
|---|---|---|
| Testes Python | `uv run pytest -q` | 241 passaram; cobertura total 94% |
| Lint | `uv run ruff check` | All checks passed |
| Tipos | `uv run mypy` | Success: no issues found in 61 source files |
| Testes da interface | `npm test --prefix web` (após `npm ci --prefix web`) | 8 arquivos, 33 testes passaram |

Existem 25 arquivos `tests/test_*.py` na base (o plano cita 28 arquivos no diretório `tests/`; a contagem aqui só considera `test_*`).

## Inventário (verificado no código)

- `BallMill`, `grinding.ball_mill_pbm` (`equipments/grinding.py`): modelo PBM; não possui parâmetro de potência.
- `HerbstFuerstenauMill`, `grinding.ball_mill_hf` (`equipments/comminution.py`): parâmetros `power_kw` (potência líquida, kW, > 0) e `se1` (S_E1, t/kWh, > 0).
- `AustinBallMill`, `grinding.ball_mill_austin` (`equipments/comminution.py`).
- `PartitionCyclone`, `grinding.partition_cyclone` (`equipments/cyclones.py`): ciclone por curva de partição.
- `PlittCyclone`, `grinding.plitt_cyclone` (`equipments/cyclones.py`): modela um único ciclone.
- Baterias em `equipments/plant.py`: `CycloneBattery` (`classification.cyclone_battery`, Plitt, 6 em paralelo) e `PartitionCycloneBattery` (`classification.partition_battery`, 6 em paralelo), ambas geradas por `parallel(...)` (classe `Parallel`).
- Solver de reciclo em `src/coreminer/solver/`: `circuit.py` (`solve_circuit`, `UnitError`) e `fixed_point.py` (`solve_fixed_point`, `ConvergenceError`).
- `project.simulate(project) -> SimulationResult` em `src/coreminer/project.py`.

## Observações

- Nenhum código-fonte foi alterado nesta etapa; só documentação.
- Os documentos `docs/superpowers/plans/` e `docs/superpowers/specs/2026-12-14-ccds-design.md` entram no mesmo commit.
