import numpy as np
import pytest

from coreminer.equipments.comminution import SagMill, SagMillParams
from coreminer.sizing import SizeGrid
from coreminer.stream import Species, Stream


@pytest.fixture
def feed() -> Stream:
    return Stream(
        SizeGrid((100000, 50000, 25000, 12500, 6300, 3150, 1500, 750)),
        (Species("hematite", 5.0), Species("quartz", 2.65)),
        np.array(
            [[30.0, 15], [25, 12], [20, 10], [15, 8], [10, 5], [8, 4], [6, 3], [5, 2], [4, 2]]
        ),
        120.0,
    )


@pytest.mark.parametrize(
    ("center", "empty_kw", "net_kw"),
    [
        (4.0, 293.685959, 3849.104227),
        (5.0, 313.618597, 4070.258359),
        (6.0, 333.276727, 4291.412492),
    ],
)
def test_morrell_cone_geometry(feed: Stream, center: float, empty_kw: float, net_kw: float) -> None:
    params = SagMill.example_params(9)
    params["centerline_length_m"] = center
    result = SagMill(SagMillParams(**params)).indicators({"feed": feed})
    assert result["Potência em vazio (kW)"] == pytest.approx(empty_kw, abs=1e-5)
    assert result["Potência líquida Morrell (kW)"] == pytest.approx(net_kw, abs=1e-5)


def test_morrell_1996_part_2_worked_example_step_4(feed: Stream) -> None:
    params = SagMill.example_params(9)
    params.update(
        mill_diameter_m=8.0,
        belly_length_m=4.0,
        centerline_length_m=6.0,
        critical_speed_pct=72.0,
        total_fill_pct=35.0,
    )
    result = SagMill(SagMillParams(**params)).indicators({"feed": feed})
    assert result["Potência em vazio (kW)"] == pytest.approx(322.0, abs=0.5)
