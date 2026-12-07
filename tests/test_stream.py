import numpy as np
import pytest

from coreminer.sizing import SizeGrid
from coreminer.stream import Species, Stream, mix

GRID = SizeGrid((200, 100))
SPECIES = (Species("hematite", 5.0), Species("quartz", 2.5))


def stream(solids: list[list[float]], water: float = 10) -> Stream:
    return Stream(GRID, SPECIES, np.array(solids, dtype=float), water)


def test_totals_by_size_and_species() -> None:
    s = stream([[10, 5], [20, 10], [20, 10]], water=25)
    assert s.solids_total_tph == 75
    assert s.solids_by_size_tph == pytest.approx([15, 30, 30])
    assert s.solids_by_species_tph == pytest.approx([50, 25])
    # volume: 50/5 + 25/2.5 = 20 m³/h de sólidos
    assert s.solids_density_t_m3 == pytest.approx(75 / 20)
    assert s.pulp_density_t_m3 == pytest.approx(100 / 45)
    assert s.solids_mass_fraction == pytest.approx(0.75)


def test_empty_stream_has_no_density() -> None:
    s = stream([[0, 0]] * 3, water=0)
    assert s.pulp_density_t_m3 is None
    assert s.solids_density_t_m3 is None
    assert s.solids_mass_fraction is None


def test_mix_conserves_each_class_and_species() -> None:
    a, b = stream([[1, 0], [2, 0], [3, 0]], 1), stream([[0, 4], [0, 5], [0, 6]], 2)
    out = mix([a, b])
    assert out.solids_tph == pytest.approx(a.solids_tph + b.solids_tph)
    assert out.water_tph == 3


def test_stream_is_immutable_and_copies_input() -> None:
    source = np.ones((3, 2))
    s = Stream(GRID, SPECIES, source, 0)
    source[0, 0] = 99
    assert s.solids_tph[0, 0] == 1
    with pytest.raises(ValueError, match="read-only"):
        s.solids_tph[0, 0] = 2


@pytest.mark.parametrize(
    ("solids", "water"),
    [([[1, 1]], 0), ([[1, -1]] * 3, 0), ([[1, np.nan]] * 3, 0), ([[1, 1]] * 3, -1)],
)
def test_rejects_invalid_flows(solids: list[list[float]], water: float) -> None:
    with pytest.raises(ValueError, match="corrente"):
        stream(solids, water)


def test_mix_rejects_different_basis() -> None:
    other = Stream(SizeGrid((300, 100)), SPECIES, np.ones((3, 2)), 0)
    with pytest.raises(ValueError, match="base"):
        mix([stream([[1, 1]] * 3), other])
    with pytest.raises(ValueError, match="base"):
        mix([])


def test_rejects_invalid_species() -> None:
    with pytest.raises(ValueError, match="Densidade"):
        Species("x", 0)
    with pytest.raises(ValueError, match="Espécies"):
        Stream(GRID, (SPECIES[0], SPECIES[0]), np.ones((3, 2)), 0)
