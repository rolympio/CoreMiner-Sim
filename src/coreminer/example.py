"""Circuito de moagem fechado, demonstrativo (valores do protótipo, não calibrados)."""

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
