"""Ponto fixo x = F(x) por Wegstein, para correntes de reciclo (vazões >= 0)."""

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray

Vector = NDArray[np.float64]


class ConvergenceError(RuntimeError):
    """O reciclo não convergiu no limite de iterações."""


@dataclass(frozen=True)
class FixedPointResult:
    values: Vector
    iterations: int
    residual: float  # norma infinito de F(x) - x
    residual_history: tuple[float, ...]


def solve_fixed_point(
    mapping: Callable[[Vector], Vector],
    initial: ArrayLike,
    *,
    tolerance: float = 1e-9,
    relative_tolerance: float = 0.0,
    max_iterations: int = 1000,
    damping: float = 0.5,
    use_wegstein: bool = True,
) -> FixedPointResult:
    """Wegstein componente a componente, com critério combinado atol + rtol * max(|x|, |f|)."""
    x = np.array(initial, dtype=np.float64)
    if (
        x.ndim != 1
        or x.size == 0
        or not _is_flow(x)
        or not (np.isfinite(tolerance) and tolerance > 0)
        or not (np.isfinite(relative_tolerance) and relative_tolerance >= 0)
        or max_iterations < 1
        or not 0 < damping <= 1
    ):
        raise ValueError("Parâmetros ou estimativas iniciais inválidos")

    previous: tuple[Vector, Vector] | None = None
    history: list[float] = []
    for iteration in range(1, max_iterations + 1):
        f = np.array(mapping(x.copy()), dtype=np.float64)
        if f.shape != x.shape or not _is_flow(f):
            raise ValueError("Mapeamento produziu vazão inválida")
        diff = np.abs(f - x)
        residual = float(np.max(diff))
        history.append(residual)
        limit = tolerance + relative_tolerance * np.maximum(np.abs(x), np.abs(f))
        if bool(np.all(diff <= limit)):
            return FixedPointResult(x, iteration, residual, tuple(history))

        step = x + damping * (f - x)
        if use_wegstein and previous is not None:
            step = _wegstein(x, f, *previous, fallback=step)
        previous = (x, f)
        x = step

    raise ConvergenceError(
        f"Wegstein não convergiu em {max_iterations} iterações; resíduo={history[-1]:.3g}"
    )


def _is_flow(v: Vector) -> bool:
    return bool(np.all(np.isfinite(v)) and np.all(v >= 0))


def _wegstein(x: Vector, f: Vector, x0: Vector, f0: Vector, *, fallback: Vector) -> Vector:
    dx = x - x0
    movable = np.abs(dx) >= 1e-12
    slope = np.divide(f - f0, dx, out=np.zeros_like(x), where=movable)
    usable = movable & (slope >= -5) & (slope < 1)
    # Reciclo alto (inclinação perto de 1): limita a aceleração em vez de descartá-la.
    slope = np.minimum(slope, 0.99)
    accelerated = np.divide(f - slope * x, 1 - slope, out=fallback.copy(), where=usable)
    # Limite de extrapolação: protege contra vazão negativa ou salto excessivo.
    cap = np.maximum(1.0, 10 * np.maximum(x, f))
    return np.where(usable & (accelerated >= 0) & (accelerated <= cap), accelerated, fallback)
