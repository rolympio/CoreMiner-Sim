from pathlib import Path

from coreminer.equipment import load_equipment_types


def test_every_equipment_has_its_own_icon() -> None:
    source = (Path(__file__).parents[1] / "web" / "src" / "icons.tsx").read_text(encoding="utf-8")
    missing = [t for t in load_equipment_types() if f"'{t}':" not in source]
    assert not missing, f"sem ícone em icons.tsx: {missing}"
