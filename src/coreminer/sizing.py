"""Malha granulométrica: aberturas de peneira decrescentes mais o fundo."""

from dataclasses import dataclass
from itertools import pairwise
from math import isfinite

import numpy as np
from numpy.typing import ArrayLike, NDArray

Vector = NDArray[np.float64]


@dataclass(frozen=True)
class SizeGrid:
    """n aberturas definem n+1 classes, da mais grossa ao fundo."""

    apertures_um: tuple[float, ...]

    def __post_init__(self) -> None:
        a = tuple(float(v) for v in self.apertures_um)
        if (
            len(a) < 2
            or not all(isfinite(v) and v > 0 for v in a)
            or any(fine >= coarse for coarse, fine in pairwise(a))
        ):
            raise ValueError("Aberturas de peneira: ao menos duas, positivas e decrescentes")
        object.__setattr__(self, "apertures_um", a)

    @property
    def n_classes(self) -> int:
        return len(self.apertures_um) + 1

    @property
    def representative_um(self) -> Vector:
        """Média geométrica dos limites; topo e fundo repetem a razão da peneira vizinha."""
        a = np.array(self.apertures_um)
        top = a[0] * a[0] / a[1]
        bottom = a[-1] * a[-1] / a[-2]
        bounds = np.concatenate(([top], a, [bottom]))
        sizes: Vector = np.sqrt(bounds[:-1] * bounds[1:])
        return sizes

    def cumulative_passing(self, class_masses: ArrayLike) -> Vector:
        """Fração passante em cada abertura, na mesma ordem das aberturas."""
        m = np.asarray(class_masses, dtype=np.float64)
        if m.shape != (self.n_classes,) or not np.all(np.isfinite(m) & (m >= 0)) or m.sum() <= 0:
            raise ValueError(
                f"Esperadas {self.n_classes} massas por classe, não negativas e não nulas"
            )
        # Soma do fino para o grosso: evita passante negativa por arredondamento.
        return np.cumsum(m[::-1])[::-1][1:] / m.sum()

    def size_at_passing(self, class_masses: ArrayLike, fraction: float) -> float | None:
        """Ex.: P80 com fraction=0.8. Interpola em log(d); None fora da faixa medida."""
        passing = self.cumulative_passing(class_masses)[::-1]
        sizes = np.array(self.apertures_um)[::-1]
        if not passing[0] <= fraction <= passing[-1]:
            return None
        i = int(np.searchsorted(passing, fraction))
        if i == 0 or passing[i] == fraction:
            return float(sizes[i])
        t = (fraction - passing[i - 1]) / (passing[i] - passing[i - 1])
        return float(sizes[i - 1] * (sizes[i] / sizes[i - 1]) ** t)
