"""Verificador rápido de ambiente e catálogo do CoreMiner-Sim."""

from __future__ import annotations

import json
from importlib.metadata import version

from coreminer.equipment import load_equipment_types
from coreminer.example import example_project
from coreminer.project import simulate


def main() -> None:
    types = load_equipment_types()
    res = simulate(example_project())
    summary = {
        "coreminer_version": version("coreminer"),
        "registered_equipment_count": len(types),
        "example_grinding_iterations": res.iterations,
        "example_grinding_global_residual_tph": res.global_residual_tph,
        "example_grinding_overflow_p80_um": next(
            (s.p80_um for s in res.streams if s.is_product), None
        ),
        "warnings": res.warnings,
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
