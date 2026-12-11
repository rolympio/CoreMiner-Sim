import numpy as np
import pytest

from coreminer.solver.fixed_point import ConvergenceError, solve_fixed_point


def test_linear_recycle_matches_analytic_solution() -> None:
    result = solve_fixed_point(lambda x: 100 + 0.8 * x, [0.0], tolerance=1e-9)
    assert result.values[0] == pytest.approx(500, abs=1e-7)
    assert result.residual < 1e-9
    assert len(result.residual_history) == result.iterations


def test_high_recycle_stays_non_negative() -> None:
    feed = np.array([10.0, 3.0])
    result = solve_fixed_point(lambda x: feed + 0.99 * x, [0.0, 0.0], tolerance=1e-8)
    assert result.values == pytest.approx([1000, 300], abs=1e-5)


def test_divergent_recycle_raises() -> None:
    with pytest.raises(ConvergenceError):
        solve_fixed_point(lambda x: x + 1, [0.0], max_iterations=20)


@pytest.mark.parametrize("initial", [[], [-1.0], [np.nan]])
def test_rejects_invalid_initial_estimate(initial: list[float]) -> None:
    with pytest.raises(ValueError, match="inválidos"):
        solve_fixed_point(lambda x: x, initial)


def test_rejects_negative_flow_from_mapping() -> None:
    with pytest.raises(ValueError, match="vazão inválida"):
        solve_fixed_point(lambda x: x - 1, [0.0])


def test_recycle_above_acceleration_limit_converges() -> None:
    result = solve_fixed_point(lambda x: 1 + 0.999 * x, [0.0], tolerance=1e-8)
    assert result.values[0] == pytest.approx(1000, abs=1e-4)


def test_relative_tolerance_scales_across_orders_of_magnitude() -> None:
    small = solve_fixed_point(
        lambda x: 0.01 + 0.8 * x, [0.0], tolerance=1e-11, relative_tolerance=1e-9
    )
    large = solve_fixed_point(
        lambda x: 10_000 + 0.8 * x, [0.0], tolerance=1e-11, relative_tolerance=1e-9
    )
    assert small.values[0] == pytest.approx(0.05, rel=1e-7)
    assert large.values[0] == pytest.approx(50_000, rel=1e-7)
    assert abs(small.iterations - large.iterations) <= 2
    with pytest.raises(ValueError, match="inválidos"):
        solve_fixed_point(lambda x: x, [0.0], relative_tolerance=-1e-6)
