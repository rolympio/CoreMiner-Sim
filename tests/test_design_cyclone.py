import numpy as np
import pytest

from coreminer.design.cyclone import size_cyclone_battery
from coreminer.equipments.cyclones import PlittCyclone
from coreminer.sizing import SizeGrid
from coreminer.stream import Species, Stream

GRID = SizeGrid((500, 200, 100, 50))
ORE = (Species("ore", 2.8),)
# 600 t/h de sólidos a 40% em massa (Cv 19%). Polpas mais densas pedem ciclones
# tão pequenos que a pressão de Plitt sai da faixa padrão para d50c de 100 µm.
FEED = Stream(GRID, ORE, np.array([[90.0], [180], [150], [100], [80]]), 900)


def _per_unit(feed: Stream, n: int) -> Stream:
    return Stream(feed.grid, feed.species, feed.solids_tph / n, feed.water_tph / n)


def test_battery_hits_target_d50c() -> None:
    design = size_cyclone_battery(FEED, 100.0)
    p = PlittCyclone(design.params).performance(_per_unit(FEED, design.n_units))
    assert p.d50c_um == pytest.approx(100.0, rel=0.02)
    assert design.d50c_um == pytest.approx(p.d50c_um)


def test_pressure_inside_band() -> None:
    design = size_cyclone_battery(FEED, 100.0)
    p = PlittCyclone(design.params).performance(_per_unit(FEED, design.n_units))
    assert 50.0 <= design.pressure_kpa <= 150.0
    assert design.pressure_kpa == pytest.approx(p.pressure_kpa)


def test_more_units_when_flow_grows() -> None:
    small = size_cyclone_battery(FEED, 100.0)
    big_feed = Stream(GRID, ORE, FEED.solids_tph * 4, FEED.water_tph * 4)
    big = size_cyclone_battery(big_feed, 100.0)
    assert big.n_units > small.n_units
    assert 50.0 <= big.pressure_kpa <= 150.0


def test_rejects_target_below_physical_range() -> None:
    with pytest.raises(ValueError, match="d50c"):
        size_cyclone_battery(FEED, 0.01)


def test_rejects_band_outside_plitt_range() -> None:
    with pytest.raises(ValueError, match="kPa"):
        size_cyclone_battery(FEED, 100.0, pressure_band_kpa=(10.0, 150.0))


def test_adds_one_spare_unit() -> None:
    design = size_cyclone_battery(FEED, 100.0)
    assert design.n_spare == 1
    assert design.warnings
