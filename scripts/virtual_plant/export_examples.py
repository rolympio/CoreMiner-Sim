"""Gera os exemplos SINTÉTICOS da planta virtual: projetos + configurações (JSON).

Moagem fechada (moinho + caixa + hidrociclone), minério de ferro (concentração) e pelotamento (disco).
Dados sintéticos do próprio CoreMiner; não são dados industriais.
Uso: uv run python scripts/virtual_plant/export_examples.py
"""

from __future__ import annotations

from pathlib import Path

from coreminer.example import example_project, iron_ore_project, pelletizing_project
from coreminer.virtual_plant.config import SettingsConfig, VirtualPlantConfig

OUT = Path(__file__).resolve().parents[2] / "examples" / "virtual_plant"
EXAMPLES = {
    "moagem-fechada": example_project,
    "concentracao-minerio-de-ferro": iron_ore_project,
    "pelotamento": pelletizing_project,
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    config = VirtualPlantConfig(
        settings=SettingsConfig(sensor_noise_relative=0.01), ua=True, da=True
    )
    for name, build in EXAMPLES.items():
        (OUT / f"{name}.project.json").write_text(
            build().model_dump_json(indent=1), encoding="utf-8"
        )
        (OUT / f"{name}.config.json").write_text(config.model_dump_json(indent=1), encoding="utf-8")
        print("gerado:", name)


if __name__ == "__main__":
    main()
