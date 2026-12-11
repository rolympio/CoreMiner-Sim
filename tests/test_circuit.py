from typing import Any

import numpy as np
import pytest

from coreminer.equipment import Equipment
from coreminer.equipments.basic import Mixer, Splitter, SplitterParams
from coreminer.equipments.cyclones import (
    PartitionCyclone,
    PartitionCycloneParams,
    PlittCyclone,
    PlittCycloneParams,
)
from coreminer.equipments.grinding import BallMill, BallMillParams
from coreminer.sizing import SizeGrid
from coreminer.solver.circuit import Connection, Port, solve_circuit
from coreminer.stream import Species, Stream

GRID = SizeGrid((200, 100))
SPECIES = (Species("hematite", 5.0), Species("quartz", 2.65))
FEED = Stream(GRID, SPECIES, np.array([[40.0, 20], [20, 10], [6, 4]]), 40)
MILL = BallMill(
    BallMillParams(
        selection_per_h=(2, 1, 0), breakage=((0, 0, 0), (0.7, 0, 0), (0.3, 1, 0)), residence_h=0.5
    )
)
CYCLONE = PartitionCyclone(PartitionCycloneParams(d50c_um=120, sharpness=2, water_to_underflow=0.2))
FEEDS = {Port("mix", "first"): FEED}


def closed_loop(cyclone: Equipment[Any]) -> tuple[dict[str, Equipment[Any]], list[Connection]]:
    units: dict[str, Equipment[Any]] = {
        "mix": Mixer(Mixer.Params()),
        "mill": MILL,
        "cyclone": cyclone,
    }
    connections = [
        Connection(Port("mix", "product"), Port("mill", "feed")),
        Connection(Port("mill", "product"), Port("cyclone", "feed")),
        Connection(Port("cyclone", "underflow"), Port("mix", "second")),
    ]
    return units, connections


def test_closed_grinding_matches_direct_linear_solution() -> None:
    result = solve_circuit(*closed_loop(CYCLONE), FEEDS, tolerance=1e-9)
    # Independente do solver: com partição fixa, o circuito é linear.
    p = MILL.params
    mill = np.linalg.inv(np.eye(3) + 0.5 * (np.eye(3) - p.breakage) @ np.diag(p.selection_per_h))
    corrected = 1 - np.exp(-np.log(2) * (GRID.representative_um / 120) ** 2)
    to_under = np.diag(0.2 + 0.8 * corrected)
    discharge = np.linalg.solve(np.eye(3) - mill @ to_under, mill @ FEED.solids_tph)

    assert result.streams[Port("mill", "product")].solids_tph == pytest.approx(discharge, abs=1e-7)
    assert result.streams[Port("mill", "product")].water_tph == pytest.approx(40 / 0.8)
    overflow = result.products[Port("cyclone", "overflow")]
    assert overflow.solids_by_species_tph == pytest.approx(FEED.solids_by_species_tph)
    assert len(result.tears) == 1
    assert result.global_residual.max_abs < 1e-6


def test_unit_balance_counts_unconnected_outputs() -> None:
    # Regressão do protótipo: o produto do divisor ficava fora do balanço (100 t/h).
    units: dict[str, Equipment[Any]] = {
        "mix": Mixer(Mixer.Params()),
        "split": Splitter(SplitterParams(fraction_to_first=0.8)),
    }
    connections = [
        Connection(Port("mix", "product"), Port("split", "feed")),
        Connection(Port("split", "first"), Port("mix", "second")),
    ]
    result = solve_circuit(units, connections, FEEDS)
    assert result.streams[Port("mix", "product")].solids_total_tph == pytest.approx(500)
    assert all(r.max_abs < 1e-5 for r in result.unit_residuals.values())


def test_plitt_in_closed_loop_converges() -> None:
    plitt = PlittCyclone(
        PlittCycloneParams(cyclone_cm=25, inlet_cm=6, vortex_cm=8, apex_cm=5, free_vortex_cm=60)
    )
    result = solve_circuit(*closed_loop(plitt), FEEDS)
    assert result.convergence is not None
    assert result.global_residual.max_abs < 1e-5


def test_open_circuit_needs_no_iteration() -> None:
    result = solve_circuit({"mill": MILL}, [], {Port("mill", "feed"): FEED})
    assert result.convergence is None
    assert result.tears == ()


@pytest.mark.parametrize(
    ("connections", "feeds", "message"),
    [
        ([], {}, "entrada"),
        ([], {Port("mill", "x"): FEED}, "entrada"),
        ([Connection(Port("mill", "x"), Port("mill", "feed"))], {}, "inexistente"),
        (
            [Connection(Port("mill", "product"), Port("mill", "feed"))],
            {Port("mill", "feed"): FEED},
            "entrada",
        ),
        ([Connection(Port("mill", "product"), Port("mill", "feed"))], {}, "malha"),
    ],
)
def test_rejects_inconsistent_flowsheet(
    connections: list[Connection], feeds: dict[Port, Stream], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        solve_circuit({"mill": MILL}, connections, feeds)


def test_error_names_the_unfed_port() -> None:
    with pytest.raises(ValueError, match=r"Falta em: mill\.feed"):
        solve_circuit({"mill": MILL}, [], {})


def test_rejects_output_connected_twice() -> None:
    units, connections = closed_loop(CYCLONE)
    connections.append(Connection(Port("cyclone", "underflow"), Port("mix", "first")))
    with pytest.raises(ValueError, match="divisor"):
        solve_circuit(units, connections, {})


def test_equipment_that_creates_mass_is_rejected() -> None:
    class Leaky(Mixer):
        def _calculate(self, inputs: object) -> dict[str, Stream]:
            return {"product": Stream(GRID, SPECIES, FEED.solids_tph * 3, 1)}

    with pytest.raises(ValueError, match="não fecha"):
        solve_circuit(
            {"x": Leaky(Mixer.Params())},
            [],
            {Port("x", "first"): FEED, Port("x", "second"): FEED},
        )


def test_scaled_circuits_converge_comparably_from_lab_to_plant() -> None:
    # Alimentação de 100 t/h escalada para bancada (0,01 t/h) e usina (10.000 t/h).
    def scaled_feed(factor: float) -> Stream:
        return Stream(GRID, SPECIES, FEED.solids_tph * factor, FEED.water_tph * factor)

    lab = solve_circuit(*closed_loop(CYCLONE), {Port("mix", "first"): scaled_feed(1e-4)})
    plant = solve_circuit(*closed_loop(CYCLONE), {Port("mix", "first"): scaled_feed(1e2)})
    assert lab.convergence is not None
    assert plant.convergence is not None
    assert abs(lab.convergence.iterations - plant.convergence.iterations) <= 2
    assert lab.global_residual.max_abs / 0.01 < 1e-6
    assert plant.global_residual.max_abs / 10_000 < 1e-6
    lab_prod = lab.products[Port("cyclone", "overflow")]
    plant_prod = plant.products[Port("cyclone", "overflow")]
    assert plant_prod.solids_tph == pytest.approx(lab_prod.solids_tph * 1e6, rel=1e-6)
