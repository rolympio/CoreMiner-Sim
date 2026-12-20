"""Circuito de moagem fechado, demonstrativo (valores do protótipo, não calibrados)."""

from contextlib import suppress
from functools import cache
from typing import Any

from pydantic import ValidationError

from coreminer.equipment import load_equipment_types
from coreminer.project import (
    ConnectionSpec,
    FeedSpec,
    PortRef,
    Position,
    Project,
    SpeciesSpec,
    UnitSpec,
)

_APERTURES = [1000.0, 500.0, 250.0, 125.0, 63.0]


def example_project() -> Project:
    types = load_equipment_types()
    layout = [
        ("misturador", "core.mixer", 40, 330),
        ("moinho", "grinding.ball_mill_pbm", 260, 0),
        ("ciclone", "grinding.partition_cyclone", 760, 120),
        ("caixa", "core.mixer", 520, 60),
    ]
    links = [
        (("misturador", "product"), ("moinho", "feed")),
        (("moinho", "product"), ("caixa", "first")),
        (("caixa", "product"), ("ciclone", "feed")),
        (("ciclone", "underflow"), ("misturador", "second")),
    ]
    return Project(
        name="Moagem em circuito fechado (demonstrativo)",
        apertures_um=_APERTURES,
        species=[SpeciesSpec(id="minério", density_t_m3=3.5)],
        units=[
            UnitSpec(
                id=uid,
                type=kind,
                params=types[kind].example_params(len(_APERTURES) + 1),
                position=Position(x=x, y=y),
            )
            for uid, kind, x, y in layout
        ],
        connections=[
            ConnectionSpec(source=PortRef(unit=a, port=b), target=PortRef(unit=c, port=d))
            for (a, b), (c, d) in links
        ],
        feeds=[
            FeedSpec(
                target=PortRef(unit="misturador", port="first"),
                solids_tph=[[20.0], [25.0], [20.0], [15.0], [12.0], [8.0]],
                water_tph=40,
            ),
            # Água de diluição na caixa da bomba: leva as polpas a densidades usuais.
            FeedSpec(
                target=PortRef(unit="caixa", port="second"),
                solids_tph=[[0.0]] * (len(_APERTURES) + 1),
                water_tph=200,
            ),
        ],
    )


def pelletizing_project() -> Project:
    """Pelotamento com retorno de finos e grossos. Valores demonstrativos."""
    apertures = [19000.0, 16000.0, 14000.0, 12500.0, 11000.0, 9000.0, 8000.0, 5000.0, 1000.0]
    types = load_equipment_types()
    layout = [
        ("retorno", "core.mixer", 560, 330),
        ("alimentador", "core.mixer", 0, 60),
        ("disco", "pelletizing.balling_disc", 280, 60),
        ("peneira", "pelletizing.roller_screen", 600, 60),
    ]
    links = [
        (("alimentador", "product"), ("disco", "feed")),
        (("disco", "green_balls"), ("peneira", "feed")),
        (("peneira", "oversize"), ("retorno", "first")),
        (("peneira", "undersize"), ("retorno", "second")),
        (("retorno", "product"), ("alimentador", "second")),
    ]
    fines = [[0.0, 0.0]] * len(apertures) + [[99.4, 0.6]]
    return Project(
        name="Pelotamento em circuito fechado (demonstrativo)",
        apertures_um=apertures,
        species=[
            SpeciesSpec(id="minério", density_t_m3=5.0),
            SpeciesSpec(id="aglomerante", density_t_m3=2.6),
        ],
        units=[
            UnitSpec(
                id=uid,
                type=kind,
                params=types[kind].example_params(len(apertures) + 1),
                position=Position(x=x, y=y),
            )
            for uid, kind, x, y in layout
        ],
        connections=[
            ConnectionSpec(source=PortRef(unit=a, port=b), target=PortRef(unit=c, port=d))
            for (a, b), (c, d) in links
        ],
        # 9% de umidade em base úmida.
        feeds=[
            FeedSpec(
                target=PortRef(unit="alimentador", port="first"), solids_tph=fines, water_tph=9.89
            )
        ],
    )


def iron_ore_project() -> Project:
    """Britagem fechada, moagem, espiral, flotação reversa do concentrado e filtro."""
    apertures = [25000.0, 12500.0, 6300.0, 2000.0, 1000.0, 500.0, 150.0, 45.0]
    n = len(apertures) + 1
    types = load_equipment_types()
    layout = [
        ("entrada", "core.mixer", 0, 120),
        ("peneira", "classification.screen", 260, 120),
        ("britador", "comminution.whiten_crusher", 130, 320),
        ("moinho", "grinding.ball_mill_pbm", 520, 320),
        ("polpa", "core.mixer", 600, 120),
        ("espiral", "concentration.gravity", 860, 120),
        ("flotacao", "concentration.flotation", 1120, 120),
        ("filtro", "dewatering.thickener", 1380, 220),
    ]
    links = [
        (("entrada", "product"), ("peneira", "feed")),
        (("peneira", "oversize"), ("britador", "feed")),
        (("britador", "product"), ("entrada", "second")),
        (("peneira", "undersize"), ("moinho", "feed")),
        (("moinho", "product"), ("polpa", "first")),
        (("polpa", "product"), ("espiral", "feed")),
        (("espiral", "concentrate"), ("flotacao", "feed")),
        (("flotacao", "tails"), ("filtro", "feed")),
    ]
    sizes = [5.0, 15, 20, 20, 10, 10, 10, 6, 4]  # % por classe
    solids = [[3.0 * s * 0.6, 3.0 * s * 0.4] for s in sizes]  # 300 t/h, 60% hematita
    # Moagem fina (P80 < 100 µm para flotação reversa) e espiral com Ep realista.
    overrides: dict[str, dict[str, object]] = {
        "moinho": {"residence_h": 8.0},
        "espiral": {"ep_t_m3": 0.8},
        # Flotação reversa: o quartzo vai à espuma; o concentrado de ferro é o "tails".
        "flotacao": {"rate_per_min": [0.002, 0.14], "entrainment": 0.1, "cell_volume_m3": 12},
        "filtro": {"underflow_solids_percent": 90},
    }
    return Project(
        name="Minério de ferro: britagem e concentração (demonstrativo)",
        apertures_um=apertures,
        species=[
            SpeciesSpec(id="hematita", density_t_m3=5.26, fe_percent=69.9, sio2_percent=0),
            SpeciesSpec(id="quartzo", density_t_m3=2.65, fe_percent=0, sio2_percent=100),
        ],
        units=[
            UnitSpec(
                id=uid,
                type=kind,
                params={**types[kind].example_params(n), **overrides.get(uid, {})},
                position=Position(x=x, y=y),
            )
            for uid, kind, x, y in layout
        ],
        connections=[
            ConnectionSpec(source=PortRef(unit=a, port=b), target=PortRef(unit=c, port=d))
            for (a, b), (c, d) in links
        ],
        feeds=[
            FeedSpec(target=PortRef(unit="entrada", port="first"), solids_tph=solids, water_tph=15),
            FeedSpec(
                target=PortRef(unit="polpa", port="second"),
                solids_tph=[[0.0, 0.0]] * n,
                water_tph=600,
            ),
        ],
    )


@cache
def _shipped_params_by_type() -> dict[str, tuple[dict[str, Any], ...]]:
    """Parâmetros dos exemplos embutidos, em cache para evitar reconstrução por simulação."""
    grouped: dict[str, list[dict[str, Any]]] = {}
    for build in (example_project, pelletizing_project, iron_ore_project):
        for unit in build().units:
            grouped.setdefault(unit.type, []).append(unit.params)
    return {kind: tuple(items) for kind, items in grouped.items()}


def unchanged_example_units(project: Project) -> list[str]:
    """Equipamentos cujos parâmetros são todos os de um exemplo, portanto não calibrados.

    Quantidade em paralelo e capacidades nominais não contam como calibração.
    Blocos `core.*` não têm parâmetro de ajuste.
    """
    types = load_equipment_types()
    n_classes = len(project.apertures_um) + 1
    shipped = _shipped_params_by_type()

    def values(kind: str, params: dict[str, Any]) -> dict[str, Any]:
        return (
            types[kind]
            .Params.model_validate(params)
            .model_dump(exclude={"units_in_parallel", "rated_solids_tph", "rated_pulp_m3h"})
        )

    found = []
    for unit in project.units:
        # No modelo do usuário o padrão é o valor dele, não uma demonstração.
        if unit.type.startswith(("core.", "usuario.")):
            continue
        references = [*shipped.get(unit.type, ()), types[unit.type].example_params(n_classes)]
        mine = values(unit.type, unit.params)
        for reference in references:
            # Plugin sem exemplo válido não pode derrubar uma simulação que já deu certo.
            with suppress(ValidationError):
                if mine == values(unit.type, reference):
                    found.append(unit.id)
                    break
    return found
