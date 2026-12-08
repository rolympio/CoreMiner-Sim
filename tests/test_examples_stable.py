"""Acusa qualquer mudança nos resultados dos três exemplos.

Mudança intencional de modelo: rode `uv run python tests/test_examples_stable.py`,
confira o diff de golden_examples.json e suba `version` do equipamento.
"""

import json
from collections.abc import Mapping
from pathlib import Path

import pytest

from coreminer.equipment import Equipment, EquipmentParams, load_equipment_types
from coreminer.example import (
    example_project,
    iron_ore_project,
    pelletizing_project,
    unchanged_example_units,
)
from coreminer.project import Project, UnitSpec, simulate
from coreminer.stream import Stream

GOLDEN = Path(__file__).with_name("golden_examples.json")
EXAMPLES = {
    "grinding": example_project,
    "pelletizing": pelletizing_project,
    "iron_ore": iron_ore_project,
}


def _numbers(project: Project) -> dict[str, list[float]]:
    return {
        f"{s.source.unit}.{s.source.port}": [
            s.water_tph,
            *s.solids_by_species_tph,
            *(s.passing_percent or []),
        ]
        for s in simulate(project).streams
    }


@pytest.mark.parametrize("name", EXAMPLES)
def test_example_results_do_not_change(name: str) -> None:
    expected = json.loads(GOLDEN.read_text(encoding="utf-8"))[name]
    found = _numbers(EXAMPLES[name]())
    assert found.keys() == expected.keys()
    for port, values in expected.items():
        assert found[port] == pytest.approx(values, rel=1e-6, abs=1e-6), port


def test_marks_units_until_a_parameter_is_changed() -> None:
    project = iron_ore_project()
    flagged = unchanged_example_units(project)
    assert {"moinho", "flotacao"} <= set(flagged)
    assert "entrada" not in flagged
    mill = next(u for u in project.units if u.id == "moinho")
    mill.params["residence_h"] = 3.9
    assert "moinho" not in unchanged_example_units(project)


def test_plugin_without_example_values_is_not_flagged(monkeypatch: pytest.MonkeyPatch) -> None:
    class Required(EquipmentParams):
        gain: float

    class Plugin(Equipment[Required]):
        type_id = "plugin.bare"
        Params = Required

        def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
            return {}

    types = {**load_equipment_types(), Plugin.type_id: Plugin}
    monkeypatch.setattr("coreminer.example.load_equipment_types", lambda: types)
    project = example_project()
    project.units.append(UnitSpec(id="extra", type="plugin.bare", params={"gain": 1}))
    assert "extra" not in unchanged_example_units(project)


if __name__ == "__main__":
    data = {name: _numbers(build()) for name, build in EXAMPLES.items()}
    GOLDEN.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8", newline="\n")
