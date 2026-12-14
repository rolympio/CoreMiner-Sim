import math

import pytest

from coreminer.design.energy import bond_specific_energy_kwh_t, feed_f80_um
from coreminer.design.schema import DesignRequest, Sourced
from coreminer.project import SpeciesSpec


def test_bond_matches_hand_calculation() -> None:
    assert bond_specific_energy_kwh_t(12.0, 10000.0, 100.0) == pytest.approx(10.8)


def test_bond_zero_when_feed_already_fine() -> None:
    assert bond_specific_energy_kwh_t(12.0, 80.0, 100.0) == 0.0
    assert bond_specific_energy_kwh_t(12.0, 100.0, 100.0) == 0.0


@pytest.mark.parametrize("bad", [0.0, -1.0, math.nan, math.inf])
def test_bond_rejects_non_positive_inputs(bad: float) -> None:
    for args in ((bad, 1000.0, 100.0), (12.0, bad, 100.0), (12.0, 1000.0, bad)):
        with pytest.raises(ValueError, match="positivo"):
            bond_specific_energy_kwh_t(*args)


def test_feed_f80_interpolates_in_log_size() -> None:
    # classes (da mais grossa à mais fina): >1000, 100-1000, <100; 10% / 50% / 40%
    request = DesignRequest(
        apertures_um=[1000.0, 100.0],
        species=[SpeciesSpec(id="a", density_t_m3=3.0), SpeciesSpec(id="b", density_t_m3=3.0)],
        feed_solids_tph=[[6.0, 4.0], [30.0, 20.0], [20.0, 20.0]],
        feed_solids_percent=70.0,
        bond_wi_kwh_t=Sourced(value=12.0, origin="A"),
        target_p80_um=100.0,
    )
    f80 = feed_f80_um(request)
    assert f80 is not None
    assert 100.0 < f80 <= 1000.0
