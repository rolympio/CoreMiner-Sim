"""Memória de cálculo do projeto inverso: o necessário para reproduzir e auditar o resultado."""

import shutil
import subprocess
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

from coreminer.design import cyclone, optimize, search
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


PACKAGE_DIR = Path(__file__).resolve().parents[1]  # src/coreminer


def software_version() -> str | None:
    try:
        return version("coreminer")
    except PackageNotFoundError:
        return None


def _git(*args: str) -> str | None:
    """Saída de um comando git na pasta do pacote; None se o git faltar ou falhar."""
    git = shutil.which("git")
    if git is None:
        return None
    try:
        done = subprocess.run(  # noqa: S603 (argumentos fixos, sem shell)
            [git, *args],
            cwd=PACKAGE_DIR,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout if done.returncode == 0 else None


def git_state() -> dict[str, Any]:
    """Commit e alterações locais do código em uso; None (com nota) quando desconhecidos.

    Só vale se o pacote estiver versionado no repositório encontrado: um pacote instalado
    dentro de outro checkout (num .venv, por exemplo) não tem o commit desse checkout.
    """
    unknown: dict[str, Any] = {"commit": None, "dirty": None}
    top = _git("rev-parse", "--show-toplevel")
    if top is None:
        return unknown | {"note": "commit desconhecido: fora de um checkout git ou sem o git"}
    inside = PACKAGE_DIR.is_relative_to(Path(top.strip()).resolve())
    if not inside or not _git("ls-files", "--", "__init__.py"):
        return unknown | {
            "note": "commit desconhecido: o pacote em uso está fora do repositório git "
            f"encontrado ({top.strip()}) ou não é versionado nele"
        }
    commit = _git("rev-parse", "HEAD")
    status = _git("status", "--porcelain", "--", ".")  # só a pasta do pacote
    return {
        "commit": (commit or "").strip() or None,
        "dirty": None if status is None else bool(status.strip()),
        "note": None,
    }


def calc_memory(request: DesignRequest, result: DesignResult) -> dict[str, Any]:
    """Requisição, versões, solver, tolerâncias, busca, equações e referências (JSON)."""
    types = load_equipment_types()
    units = result.project.units if result.project else []
    achieved, target = result.achieved_p80_um, request.target_p80_um
    return {
        "status": result.status,
        # A requisição inteira: DesignRequest.model_validate(memória["request"]) a refaz.
        "request": request.model_dump(mode="json"),
        "software": {
            "name": "coreminer",
            "version": software_version(),
            **git_state(),
            "dirty_scope": "dirty cobre só a pasta do pacote (src/coreminer); mudanças fora "
            "dela, como em pyproject.toml, não são detectadas.",
        },
        "solver": {
            "simulation": "coreminer.project.simulate (reciclo por ponto fixo de Wegstein)",
            "search": search.DESCRIPTIONS[request.search_method],
            "search_seed": "ignorada (método determinístico)"
            if request.search_method in search.DETERMINISTIC
            else f"{request.seed} (método estocástico)",
            "refinement": "scipy.optimize.brentq na potência (xtol 1e-3 kW)",
        },
        "tolerances": {
            "p80_relative": request.p80_tolerance,
            "global_residual_tph": optimize.max_residual_tph(request),
            "global_residual_rule": f"max({optimize.MIN_GLOBAL_RESIDUAL_TPH:g} t/h, "
            f"{optimize.RESIDUAL_RELATIVE:g} × (sólidos + água) da alimentação nova); "
            "hipótese, origem D",
            "max_circulating_load_percent": request.effective_max_circulating_load_percent,
            "max_circulating_load_source": request.circulating_load_limit_origin(),
            "cyclone_feed_solids_percent": list(optimize.CYCLONE_FEED_SOLIDS_PERCENT),
            "cyclone_pressure_kpa": list(optimize.PRESSURE_BAND_KPA),
            "max_cut_corrections": optimize.MAX_CORRECTIONS,
        },
        "p80": {
            "target_um": request.target_p80_um,
            "achieved_um": achieved,
            "deviation_percent": None if achieved is None else 100 * (achieved / target - 1),
            "tolerance_percent": 100 * request.p80_tolerance,
            "note": "O P80 aceito pode estar em qualquer ponto da faixa de ±tolerância do alvo.",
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
