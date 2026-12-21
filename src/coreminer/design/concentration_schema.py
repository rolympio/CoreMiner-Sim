"""Esquemas de pedido e resultado da síntese de concentração (CCDS Etapa 2)."""

from math import isfinite
from typing import Any, Literal

from pydantic import Field, model_validator

from coreminer.design.schema import (
    MAX_BOND_WI_KWH_T,
    MAX_SPECIES,
    DesignResult,
    SearchMethod,
    Sourced,
    _Model,
)
from coreminer.project import Project, SpeciesSpec
from coreminer.sizing import SizeGrid

# A simulação escala ~linearmente com as peneiras (0,4 s com 8, 14 s com 100 no maior circuito);
# a síntese roda centenas de simulações, então aceita menos que a Etapa 1 (MAX_APERTURES = 100).
# Controle de engenharia, não é física; acima disso o pedido é recusado, nunca reduzido.
SYNTHESIS_MAX_APERTURES = 20

Technology = Literal["magnetic", "spiral", "flotation", "deslime", "regrind"]


class ConcentrationRequest(_Model):
    apertures_um: list[float]
    species: list[SpeciesSpec]  # >= 2, todas com fe_percent e sio2_percent
    feed_solids_tph: list[list[float]]  # [classe][espécie], alimentação nova total
    feed_solids_percent: float = Field(gt=0, lt=100)
    bond_wi_kwh_t: Sourced[float]
    min_fe_percent: float = Field(gt=0, le=100)
    max_sio2_percent: float = Field(ge=0, le=100)
    product_p80_um: float = Field(gt=0)
    min_fe_recovery_percent: float | None = Field(default=None, ge=0, le=100)
    allowed_technologies: list[Technology] | None = None  # None = todas
    forbidden_technologies: list[Technology] = Field(default_factory=list)
    max_flotation_stages: int = Field(2, ge=0, le=3)
    max_scavengers: int = Field(1, ge=0, le=2)
    max_regrinds: int = Field(1, ge=0, le=2)
    search_method: SearchMethod = "differential_evolution"
    seed: int = Field(default=0, ge=0)
    evaluations_per_candidate: int = Field(30, ge=10, le=2000)
    max_candidates: int = Field(60, ge=1, le=200)
    # Teto da síntese inteira: o tempo do projeto da moagem (Etapa 1) é descontado dele, e o teto
    # só é conferido entre candidatos (um candidato iniciado termina).
    time_budget_s: float = Field(900.0, gt=0, le=3600)

    @model_validator(mode="after")
    def _consistent(self) -> "ConcentrationRequest":
        # Mesmas checagens de DesignRequest; limites antes da malha.
        if len(self.apertures_um) > SYNTHESIS_MAX_APERTURES:
            raise ValueError(
                f"Malha: a síntese aceita no máximo {SYNTHESIS_MAX_APERTURES} aberturas "
                f"(recebidas {len(self.apertures_um)}); reduza a malha, o pedido não é reduzido "
                "sozinho"
            )
        if len(self.species) > MAX_SPECIES:
            raise ValueError(
                f"Espécies: no máximo {MAX_SPECIES} espécies (recebidas {len(self.species)})"
            )
        if len(self.species) < 2:
            raise ValueError("Espécies: a concentração precisa de pelo menos 2 espécies")
        if any(s.fe_percent is None or s.sio2_percent is None for s in self.species):
            raise ValueError("Espécies: todas precisam de fe_percent e sio2_percent")
        grid = SizeGrid(tuple(self.apertures_um))
        if len(self.feed_solids_tph) != grid.n_classes:
            raise ValueError(
                f"Alimentação: {grid.n_classes} linhas (aberturas + 1), "
                f"recebidas {len(self.feed_solids_tph)}"
            )
        if any(len(row) != len(self.species) for row in self.feed_solids_tph):
            raise ValueError(f"Alimentação: uma coluna por espécie ({len(self.species)})")
        values = [v for row in self.feed_solids_tph for v in row]
        if not all(isfinite(v) and v >= 0 for v in values):
            raise ValueError("Alimentação: valores finitos e não negativos")
        if not isfinite(total := sum(values)):
            raise ValueError("Alimentação: a soma dos sólidos não é um número finito")
        if total <= 0:
            raise ValueError("Alimentação total de sólidos deve ser maior que zero")
        if not 0 < self.bond_wi_kwh_t.value <= MAX_BOND_WI_KWH_T:
            raise ValueError(
                f"Bond Wi deve ser maior que zero e no máximo {MAX_BOND_WI_KWH_T:g} kWh/t"
            )
        both = set(self.allowed_technologies or []) & set(self.forbidden_technologies)
        if both:
            raise ValueError(f"Tecnologia permitida e proibida ao mesmo tempo: {sorted(both)}")
        return self


class AlternativeMetrics(_Model):
    fe_grade_percent: float
    sio2_grade_percent: float
    fe_recovery_percent: float
    mass_recovery_percent: float
    p80_um: float | None = None
    # Só a energia de cominuição; flotação, separação magnética e espirais não têm modelo.
    comminution_energy_kwh_t: float | None = None


class Alternative(_Model):
    topology_id: str
    description: str
    project: Project
    metrics: AlternativeMetrics
    design_variables: dict[str, float]
    active_constraints: list[str]
    experimental: list[str] = Field(default_factory=list)
    missing_data: list[str]


class RejectedCandidate(_Model):
    topology_id: str
    description: str
    reason_code: str
    reason: str
    best_values: dict[str, float] = Field(default_factory=dict)


class ConcentrationResult(_Model):
    status: Literal["ok", "no_feasible", "infeasible_request"]
    alternatives: list[Alternative] = Field(default_factory=list)
    rejected: list[RejectedCandidate] = Field(default_factory=list)
    pareto_ids: list[str] = Field(default_factory=list)
    diagnosis: list[str] = Field(default_factory=list)
    missing_data: list[str] = Field(default_factory=list)
    experimental: list[str] = Field(default_factory=list)
    grinding: DesignResult | None = None
    search: dict[str, Any] = Field(default_factory=dict)
    stopped_by: Literal["time", "max_candidates"] | None = None
