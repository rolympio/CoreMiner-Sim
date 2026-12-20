"""SCI-R02: characterize aggregate flows and equal loading in the v1 models."""

from typing import Any

import numpy as np
import pytest

from coreminer.equipment import Equipment
from coreminer.equipments.classification import IdealScreen
from coreminer.equipments.dewatering import DewateringScreen
from coreminer.equipments.gravity_models import KnelsonConcentrator
from coreminer.sizing import SizeGrid
from coreminer.stream import Species, Stream


@pytest.mark.parametrize(
    ("model", "field", "control", "changed"),
    [
        (IdealScreen, "units_in_parallel", "efficiency", 0.65),
        (KnelsonConcentrator, "units_in_parallel", "max_heavy_recovery_pct", 55.0),
        (DewateringScreen, "screen_width_m", "screen_length_m", 1.829),
    ],
)
@pytest.mark.parametrize("factor", [2, 3, 5])
@pytest.mark.parametrize("scale", [0.25, 1.0, 4.0])
@pytest.mark.parametrize("water", [80.0, 240.0])
def test_capacity_sensitivity_v1(
    model: type[Equipment[Any]],
    field: str,
    control: str,
    changed: float,
    factor: int,
    scale: float,
    water: float,
) -> None:
    grid = SizeGrid((2000, 1000, 500, 250, 125, 63))
    species = (Species("hematite", 5.0), Species("quartz", 2.65))
    solids = scale * np.array([[10.0, 6], [20, 12], [25, 15], [20, 12], [12, 8], [8, 5], [5, 2]])
    feed = Stream(grid, species, solids, water * scale)
    partial = Stream(grid, species, solids / factor, feed.water_tph / factor)
    params = model.example_params(grid.n_classes)

    def evaluate(
        stream: Stream, changes: dict[str, float]
    ) -> tuple[dict[str, Stream], dict[str, float]]:
        unit = model(model.Params.model_validate(params | changes))
        inputs = {"feed": stream}
        outputs = unit.calculate(inputs)
        np.testing.assert_allclose(
            sum(out.solids_tph for out in outputs.values()), stream.solids_tph, rtol=0, atol=1e-10
        )
        assert sum(out.water_tph for out in outputs.values()) == pytest.approx(
            stream.water_tph, rel=0, abs=1e-10
        )
        return outputs, unit.indicators(inputs)

    base, indicators = evaluate(feed, {})
    scaled, reported = evaluate(feed, {field: params[field] * factor})
    split, _ = evaluate(partial, {})
    positive, _ = evaluate(feed, {control: changed})
    assert reported == indicators
    assert set(base) == set(scaled) == set(split) == set(positive)
    for port, reference in base.items():
        np.testing.assert_array_equal(scaled[port].solids_tph, reference.solids_tph)
        assert scaled[port].water_tph == reference.water_tph
        np.testing.assert_allclose(
            factor * split[port].solids_tph, reference.solids_tph, rtol=0, atol=1e-10
        )
        assert factor * split[port].water_tph == pytest.approx(
            reference.water_tph, rel=0, abs=1e-10
        )
    assert any(
        abs(positive[k].water_tph - v.water_tph) > 1e-8
        or np.max(np.abs(positive[k].solids_tph - v.solids_tph)) > 1e-8
        for k, v in base.items()
    )
