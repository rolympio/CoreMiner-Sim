"""Exemplo mínimo verificado de criação e simulação programática usando o solver oficial."""

from __future__ import annotations

from coreminer.equipment import load_equipment_types
from coreminer.project import (
    ConnectionSpec,
    FeedSpec,
    PortRef,
    Project,
    SpeciesSpec,
    UnitSpec,
    simulate,
)


def build_and_run() -> None:
    types = load_equipment_types()
    apertures = [1000.0, 500.0, 250.0, 125.0, 63.0]
    n_classes = len(apertures) + 1

    project = Project(
        name="Exemplo programático mínimo (circuito fechado)",
        apertures_um=apertures,
        species=[SpeciesSpec(id="minerio", density_t_m3=3.5)],
        units=[
            UnitSpec(id="mix", type="core.mixer", params={"n_inputs": 2}),
            UnitSpec(
                id="mill",
                type="grinding.ball_mill_pbm",
                params=types["grinding.ball_mill_pbm"].example_params(n_classes),
            ),
            UnitSpec(id="sump", type="core.mixer", params={"n_inputs": 2}),
            UnitSpec(
                id="cyc",
                type="grinding.partition_cyclone",
                params=types["grinding.partition_cyclone"].example_params(n_classes),
            ),
        ],
        connections=[
            ConnectionSpec(
                source=PortRef(unit="mix", port="product"),
                target=PortRef(unit="mill", port="feed"),
            ),
            ConnectionSpec(
                source=PortRef(unit="mill", port="product"),
                target=PortRef(unit="sump", port="first"),
            ),
            ConnectionSpec(
                source=PortRef(unit="sump", port="product"),
                target=PortRef(unit="cyc", port="feed"),
            ),
            ConnectionSpec(
                source=PortRef(unit="cyc", port="underflow"),
                target=PortRef(unit="mix", port="second"),
            ),
        ],
        feeds=[
            FeedSpec(
                target=PortRef(unit="mix", port="first"),
                solids_tph=[[20.0], [25.0], [20.0], [15.0], [12.0], [8.0]],
                water_tph=40.0,
            ),
            FeedSpec(
                target=PortRef(unit="sump", port="second"),
                solids_tph=[[0.0]] * n_classes,
                water_tph=200.0,
            ),
        ],
    )

    result = simulate(project)
    product = next(s for s in result.streams if s.is_product)
    print(f"Iterações Wegstein: {result.iterations}")
    print(f"Resíduo global: {result.global_residual_tph:.3e} t/h")
    print(
        f"Produto ({product.source.unit}.{product.source.port}): "
        f"{product.solids_tph:.2f} t/h, P80={product.p80_um:.2f} µm"
    )
    if result.example_units:
        print(
            f"AVISO — unidades com parâmetros de exemplo (não calibrados): {result.example_units}"
        )


if __name__ == "__main__":
    build_and_run()
