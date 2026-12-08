from pathlib import Path

from coreminer.equipment import load_equipment_types
from coreminer.example import pelletizing_project
from coreminer.project import simulate
from coreminer.spreadsheet import to_csv

SOURCE = (Path(__file__).parents[1] / "web" / "src" / "help.ts").read_text(encoding="utf-8")


def test_every_parameter_has_an_explanation_on_screen() -> None:
    missing = sorted(
        {
            name
            for cls in load_equipment_types().values()
            for name in cls.Params.model_fields
            if f"\n  {name}:" not in SOURCE
        }
    )
    assert not missing, f"sem explicação em help.ts: {missing}"


def test_pellet_spreadsheet_uses_centimetres() -> None:
    project = pelletizing_project()
    text = to_csv(project, simulate(project)).decode("utf-8-sig")
    assert "P80 (cm)" in text
    assert "Abertura (cm)" in text
    assert "\n1,9;" in text
