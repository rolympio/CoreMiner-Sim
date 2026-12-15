"""Compara os métodos de busca do projeto de moagem no caso sintético padrão dos testes.

Uso: uv run python scripts/bench_search_methods.py [popsize maxiter]
(padrão 8 25 = orçamento de design_grinding, 624 avaliações). Leva alguns minutos.
Métodos estocásticos rodam com as sementes 0, 1 e 2; direct e shgo, uma vez (ignoram a semente).
"""

import platform
import sys
import time
from datetime import date

import scipy

from coreminer.design.optimize import design_grinding
from coreminer.design.schema import DesignRequest, Sourced
from coreminer.design.search import DETERMINISTIC, evaluation_budget
from coreminer.project import SpeciesSpec

METHODS = ("differential_evolution", "direct", "shgo", "dual_annealing", "bayesian")


def request(method: str, seed: int) -> DesignRequest:
    # O mesmo caso de tests/test_design_optimize.py: 100 t/h, F80 1000 µm, Wi 12, P80 150 µm.
    return DesignRequest(
        apertures_um=[1000.0, 500.0, 250.0, 125.0, 63.0],
        species=[SpeciesSpec(id="minério", density_t_m3=3.5)],
        feed_solids_tph=[[20.0], [25.0], [20.0], [15.0], [12.0], [8.0]],
        feed_solids_percent=70.0,
        bond_wi_kwh_t=Sourced(value=12.0, origin="D"),
        target_p80_um=150.0,
        search_method=method,
        seed=seed,
    )


def main() -> None:
    popsize, maxiter = (int(a) for a in sys.argv[1:3]) if len(sys.argv) > 2 else (8, 25)
    print(
        f"# {date.today()} · {platform.processor() or platform.machine()} · "
        f"Python {platform.python_version()} · SciPy {scipy.__version__}"
    )
    print(
        f"# popsize {popsize}, maxiter {maxiter}: orçamento "
        f"{evaluation_budget(popsize, maxiter, 3)} avaliações da busca"
    )
    header = (
        "método",
        "semente",
        "avaliações",
        "simul. confirm.",
        "tempo (s)",
        "P80 (µm)",
        "energia (kWh/t)",
        "carga circ. (%)",
        "status",
    )
    print(" | ".join(header))
    for method in METHODS:
        for seed in (0,) if method in DETERMINISTIC else (0, 1, 2):
            start = time.perf_counter()
            result = design_grinding(request(method, seed), popsize=popsize, maxiter=maxiter)
            elapsed = time.perf_counter() - start
            row = (
                method,
                "—" if method in DETERMINISTIC else str(seed),
                str(result.search.get("evaluations")),
                str(result.search.get("confirm_simulations")),
                f"{elapsed:.1f}",
                f"{result.achieved_p80_um:.1f}" if result.achieved_p80_um else "—",
                f"{result.specific_energy_kwh_t:.3f}" if result.specific_energy_kwh_t else "—",
                f"{result.circulating_load_percent:.0f}"
                if result.circulating_load_percent
                else "—",
                result.status,
            )
            print(" | ".join(row), flush=True)


if __name__ == "__main__":
    main()
