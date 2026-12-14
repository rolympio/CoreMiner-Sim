import math

import pytest

from coreminer.design.mill import SINGLE_MILL_MAX_DIAMETER_M, mill_power_kw, size_mill


def test_power_matches_source_worked_example() -> None:
    # Cálculo manual independente em docs/models/projeto_inverso.md (a fonte não traz
    # exemplo resolvido): D = 4,0 m, L = 6,0 m, J = 0,35, Cs = 0,75 → 1396,4 kW.
    assert mill_power_kw(4.0, 6.0, 0.35, 0.75) == pytest.approx(1396.4, rel=1e-3)


def test_power_grows_with_diameter_and_length() -> None:
    base = mill_power_kw(4.0, 6.0, 0.35, 0.75)
    assert mill_power_kw(4.5, 6.0, 0.35, 0.75) > base
    assert mill_power_kw(4.0, 7.0, 0.35, 0.75) > base


def test_size_mill_reproduces_requested_power() -> None:
    m = size_mill(2000.0)
    assert m.n_mills == 1
    assert m.length_m == pytest.approx(1.5 * m.diameter_m)
    assert m.absorbed_power_kw == pytest.approx(2000.0, rel=0.01)
    power = mill_power_kw(m.diameter_m, m.length_m, m.ball_filling, m.critical_speed_fraction)
    assert power == pytest.approx(2000.0, rel=0.01)


def test_size_mill_splits_into_two_when_over_single_mill_limit() -> None:
    limit_kw = mill_power_kw(
        SINGLE_MILL_MAX_DIAMETER_M, 1.5 * SINGLE_MILL_MAX_DIAMETER_M, 0.35, 0.75
    )
    m = size_mill(1.5 * limit_kw)
    assert m.n_mills == 2
    assert m.diameter_m <= SINGLE_MILL_MAX_DIAMETER_M
    per_mill = mill_power_kw(m.diameter_m, m.length_m, m.ball_filling, m.critical_speed_fraction)
    assert 2 * per_mill == pytest.approx(1.5 * limit_kw, rel=0.01)
    assert m.absorbed_power_kw == pytest.approx(1.5 * limit_kw, rel=0.01)


@pytest.mark.parametrize("power", [0.0, -10.0, math.nan, math.inf])
def test_size_mill_rejects_non_positive_power(power: float) -> None:
    with pytest.raises(ValueError, match="Potência requerida"):
        size_mill(power)
