import pytest

from coreminer.sizing import SizeGrid

GRID = SizeGrid((400, 200, 100))


def test_pan_is_an_explicit_class() -> None:
    assert GRID.n_classes == 4


def test_representative_sizes_are_geometric_means_with_extrapolated_ends() -> None:
    r = 2**0.5
    assert GRID.representative_um == pytest.approx([400 * r, 200 * r, 100 * r, 100 / r])


def test_passing_is_measured_at_apertures() -> None:
    assert GRID.cumulative_passing([1, 2, 3, 4]) == pytest.approx([0.9, 0.7, 0.4])


def test_size_at_passing_interpolates_in_log_size() -> None:
    assert GRID.size_at_passing([1, 2, 3, 4], 0.8) == pytest.approx(200 * 2**0.5)
    assert GRID.size_at_passing([1, 2, 3, 4], 0.7) == pytest.approx(200)


def test_size_at_passing_never_extrapolates() -> None:
    assert GRID.size_at_passing([1, 2, 3, 4], 0.95) is None
    assert GRID.size_at_passing([1, 2, 3, 4], 0.2) is None


@pytest.mark.parametrize("apertures", [(100,), (100, 200), (100, 100), (100, 0), (float("inf"), 1)])
def test_rejects_invalid_apertures(apertures: tuple[float, ...]) -> None:
    with pytest.raises(ValueError, match="peneira"):
        SizeGrid(apertures)


@pytest.mark.parametrize("masses", [[1, 2, 3], [0, 0, 0, 0], [1, -1, 1, 1]])
def test_rejects_invalid_class_masses(masses: list[float]) -> None:
    with pytest.raises(ValueError, match="classe"):
        GRID.cumulative_passing(masses)
