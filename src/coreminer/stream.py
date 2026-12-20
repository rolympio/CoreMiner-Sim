"""Corrente de polpa: sólidos por classe de tamanho e por espécie, mais água."""

from collections.abc import Sequence
from dataclasses import dataclass
from math import isfinite

import numpy as np
from numpy.typing import NDArray

from coreminer.sizing import SizeGrid

WATER_DENSITY_T_M3 = 1.0


@dataclass(frozen=True)
class Species:
    id: str
    density_t_m3: float

    def __post_init__(self) -> None:
        if not (isfinite(self.density_t_m3) and self.density_t_m3 > 0):
            raise ValueError(f"Densidade inválida: {self.id}")


@dataclass(frozen=True, eq=False)
class Stream:
    """solids_tph tem forma (classes, espécies). Imutável."""

    grid: SizeGrid
    species: tuple[Species, ...]
    solids_tph: NDArray[np.float64]
    water_tph: float

    def __post_init__(self) -> None:
        if not self.species or len({s.id for s in self.species}) != len(self.species):
            raise ValueError("Espécies ausentes ou duplicadas")
        solids = np.array(self.solids_tph, dtype=np.float64)
        shape = (self.grid.n_classes, len(self.species))
        if solids.shape != shape:
            raise ValueError(
                f"Sólidos da corrente com forma {solids.shape}; "
                f"esperadas {shape[0]} classes de tamanho "
                f"e {shape[1]} minerais"
            )
        if not np.all(np.isfinite(solids) & (solids >= 0)):
            raise ValueError("Vazão de sólidos da corrente negativa ou não numérica")
        if not (isfinite(self.water_tph) and self.water_tph >= 0):
            raise ValueError("Vazão de água da corrente negativa ou não numérica")
        solids.setflags(write=False)
        object.__setattr__(self, "solids_tph", solids)

    @property
    def solids_total_tph(self) -> float:
        return float(self.solids_tph.sum())

    @property
    def solids_by_size_tph(self) -> NDArray[np.float64]:
        return self.solids_tph.sum(axis=1)

    @property
    def solids_by_species_tph(self) -> NDArray[np.float64]:
        return self.solids_tph.sum(axis=0)

    @property
    def _solids_m3h(self) -> float:
        densities = np.array([s.density_t_m3 for s in self.species])
        return float((self.solids_by_species_tph / densities).sum())

    @property
    def solids_density_t_m3(self) -> float | None:
        volume = self._solids_m3h
        return self.solids_total_tph / volume if volume > 0 else None

    @property
    def pulp_volume_m3h(self) -> float:
        return self._solids_m3h + self.water_tph / WATER_DENSITY_T_M3

    @property
    def pulp_density_t_m3(self) -> float | None:
        """Volumes aditivos."""
        volume = self.pulp_volume_m3h
        return (self.solids_total_tph + self.water_tph) / volume if volume > 0 else None

    @property
    def solids_mass_fraction(self) -> float | None:
        total = self.solids_total_tph + self.water_tph
        return self.solids_total_tph / total if total > 0 else None


def mix(streams: Sequence[Stream]) -> Stream:
    """Soma ideal; todas as correntes precisam da mesma malha e das mesmas espécies."""
    if not streams or any(
        s.grid != streams[0].grid or s.species != streams[0].species for s in streams
    ):
        raise ValueError("Correntes sem base comum de malha e espécies")
    return Stream(
        streams[0].grid,
        streams[0].species,
        np.sum([s.solids_tph for s in streams], axis=0),
        sum(s.water_tph for s in streams),
    )
