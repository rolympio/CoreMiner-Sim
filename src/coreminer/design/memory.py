"""Memória de cálculo do projeto inverso: o necessário para reproduzir e auditar o resultado."""

import shutil
import subprocess
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

from coreminer.design import cyclone, optimize
from coreminer.design.schema import DesignRequest, DesignResult
from coreminer.equipment import load_equipment_types

EQUATIONS = [
    "Potência do moinho (Bond na forma de Austin 1990, Eq. 6): "
    "P = 7,33·J·(1 − 0,937·J)·φc·(1 − 0,1/2^(9 − 10·φc))·ρb·L·D^2,3 [kW].",
    "Energia específica de Bond (verificação): W = 10·Wi·(1/√P80 − 1/√F80) [kWh/t].",
    "Energia específica do projeto: potência do moinho / alimentação nova de sólidos [kWh/t].",
    "Carga circulante: 100·(sólidos no underflow do ciclone) / (alimentação nova) [%].",
    "Bateria de hidrociclones: correlações de Plitt (equipamento classification.cyclone_battery).",
]

# Só as referências citadas em docs/models/projeto_inverso.md, como escritas lá.
REFERENCES = [
    'Austin, L. G., "A mill power equation for SAG mills", Minerals & Metallurgical '
    "Processing, fevereiro de 1990, p. 58, Eq. (6).",
    'AusIMM, Minerals Processing Toolbox: "Grinding Mill Computer Model – Standard Mill '
    'Programmes", MILLCALCv2a, 19/02/2004, pp. 15–16.',
    'Soares, A.; Almeida, J. (Metso, Brasil), "Multi-Compartment Rod/Ball Mill Evaluation on '
    'Bauxite Operation", eq. 4.',
    'Rogers, R. S. C.; Austin, L. G.; Brame, K. A., "Mill sizing for phosphate grinding in '
    'mills of 0.2 to 5 meters in diameter", Minerals and Metallurgical Processing, novembro '
    "de 1986.",
    'Arbiter, N.; Harris, C. C., "Scale-Up Problems With Large Ball Mills", Minerals and '
    "Metallurgical Processing, maio de 1984.",
]


def software_version() -> str | None:
    try:
        return version("coreminer")
    except PackageNotFoundError:
        return None


def git_commit() -> str | None:
    """Commit do código em uso; None fora de um checkout git ou sem o git instalado."""
    git = shutil.which("git")
    if git is None:
        return None
    try:
        done = subprocess.run(  # noqa: S603 (argumentos fixos)
            [git, "rev-parse", "HEAD"],
            cwd=Path(__file__).parent,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if done.returncode != 0:
        return None
    return done.stdout.strip() or None


def calc_memory(request: DesignRequest, result: DesignResult) -> dict[str, Any]:
    """Versões, solver, tolerâncias, busca, equações e referências do resultado (JSON)."""
    types = load_equipment_types()
    units = result.project.units if result.project else []
    return {
        "status": result.status,
        "software": {"name": "coreminer", "version": software_version(), "commit": git_commit()},
        "solver": {
            "simulation": "coreminer.project.simulate (reciclo por ponto fixo de Wegstein)",
            "search": "scipy.optimize.differential_evolution (polish=False)",
            "refinement": "scipy.optimize.brentq na potência (xtol 1e-3 kW)",
        },
        "tolerances": {
            "p80_relative": request.p80_tolerance,
            "global_residual_tph": optimize.MAX_GLOBAL_RESIDUAL_TPH,
            "max_circulating_load_percent": optimize.MAX_CIRCULATING_LOAD_PERCENT,
            "cyclone_feed_solids_percent": list(optimize.CYCLONE_FEED_SOLIDS_PERCENT),
            "cyclone_pressure_kpa": list(optimize.PRESSURE_BAND_KPA),
            "max_cut_corrections": optimize.MAX_CORRECTIONS,
        },
        "optimizer": result.search,
        "models": {
            "equipment": {u.type: types[u.type].version for u in units},
            "design": {
                "mill_power": "Bond na forma de Austin (1990), Eq. (6); origem C, experimental",
                "energy_check": "Lei de Bond (verificação de ordem de grandeza)",
                "cyclone_battery": "Correlações de Plitt; proporções geométricas "
                f"Di/Dc {cyclone.INLET_RATIO}, Do/Dc {cyclone.VORTEX_RATIO}, "
                f"Du/Dc {cyclone.APEX_RATIO}, h/Dc {cyclone.FREE_VORTEX_RATIO} (origem D)",
            },
        },
        "equations": EQUATIONS,
        "references": REFERENCES,
        "experimental": result.experimental,
        "missing_data": result.missing_data,
    }
