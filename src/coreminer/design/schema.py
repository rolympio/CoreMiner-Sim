"""Esquemas de requisição e resultado do projeto inverso de moagem."""

from math import isfinite
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from coreminer.equipments.cyclones import PlittCycloneParams
from coreminer.project import Project, SpeciesSpec
from coreminer.sizing import SizeGrid

# A medido, B comparável, C literatura, D hipótese, E desconhecido.
DataOrigin = Literal["A", "B", "C", "D", "E"]
# Método de busca global (docs/models/metodos_de_busca.md).
SearchMethod = Literal["differential_evolution", "direct", "shgo", "dual_annealing", "bayesian"]

# Teto do Wi de Bond: só barra erro de digitação (minérios muito duros ficam perto de 30
# kWh/t). Hipótese, origem D.
MAX_BOND_WI_KWH_T = 100.0
# Padrão do limite de carga circulante (hipótese de engenharia, origem D, sem fonte).
MAX_CIRCULATING_LOAD_PERCENT = 400.0
# Origem do limite, igual em mensagens, premissas e memória de cálculo.
LOAD_LIMIT_DEFAULT_ORIGIN = "hipótese, origem D"
LOAD_LIMIT_USER_ORIGIN = "definido pelo usuário"
# Mesmos limites de Project (apertures_um e species), para o projeto gerado sempre abrir.
MAX_APERTURES = 100
MAX_SPECIES = 50


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Sourced[T](_Model):
    """Valor com a classe de origem do dado; a origem é obrigatória."""

    value: T
    origin: DataOrigin


class DesignRequest(_Model):
    apertures_um: list[float]
    species: list[SpeciesSpec] = Field(min_length=1)
    feed_solids_tph: list[list[float]]  # [classe][espécie]
    feed_solids_percent: float = Field(gt=0, lt=100)
    bond_wi_kwh_t: Sourced[float]
    target_p80_um: float = Field(gt=0)
    p80_tolerance: float = Field(default=0.02, gt=0, lt=1)
    max_mill_power_kw: float | None = Field(default=None, gt=0)
    seed: int = Field(default=0, ge=0)  # só os métodos estocásticos a usam; direct e shgo não
    search_method: SearchMethod = "differential_evolution"
    # Limite de simulações da confirmação com a bateria Plitt (parâmetro numérico, não físico):
    # sem ele o pior caso inviável chega a ~336 simulações; o caso típico usa menos de 20.
    max_confirm_simulations: int = Field(default=120, ge=1, le=10000)
    # Carga circulante MÁXIMA aceita (sólidos do underflow / sólidos da alimentação nova, %).
    # None (ou ausente) = padrão de 400%, hipótese de projeto, origem D; qualquer número
    # informado, inclusive 400, é valor do usuário. A informação fica no valor (sobrevive a
    # ida e volta em JSON).
    # O teto de 2000% (5× o padrão) só barra erro de digitação; não é dado de literatura.
    max_circulating_load_percent: float | None = Field(default=None, gt=0, le=2000)

    @property
    def effective_max_circulating_load_percent(self) -> float:
        """Limite de carga circulante em uso: o informado ou o padrão."""
        if self.max_circulating_load_percent is None:
            return MAX_CIRCULATING_LOAD_PERCENT
        return self.max_circulating_load_percent

    def circulating_load_limit_origin(self) -> str:
        """Origem do limite de carga circulante: hipótese D (padrão) ou valor do usuário."""
        if self.max_circulating_load_percent is None:
            return LOAD_LIMIT_DEFAULT_ORIGIN
        return LOAD_LIMIT_USER_ORIGIN

    @model_validator(mode="after")
    def _consistent(self) -> "DesignRequest":
        # Antes da malha; com as aberturas limitadas, as linhas da alimentação também ficam.
        if len(self.apertures_um) > MAX_APERTURES:
            raise ValueError(
                f"Malha: no máximo {MAX_APERTURES} aberturas (recebidas {len(self.apertures_um)})"
            )
        if len(self.species) > MAX_SPECIES:
            raise ValueError(
                f"Espécies: no máximo {MAX_SPECIES} espécies (recebidas {len(self.species)})"
            )
        grid = SizeGrid(tuple(self.apertures_um))  # ValueError vira erro de validação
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
        return self


class MillDesign(_Model):
    diameter_m: float = Field(gt=0)
    length_m: float = Field(gt=0)
    absorbed_power_kw: float = Field(gt=0)
    ball_filling: float = Field(gt=0, lt=1)
    critical_speed_fraction: float = Field(gt=0, lt=1)
    n_mills: int = Field(default=1, ge=1)


class CycloneDesign(_Model):
    n_units: int = Field(ge=1)
    n_spare: int = Field(default=0, ge=0)
    params: PlittCycloneParams
    pressure_kpa: float = Field(gt=0)
    d50c_um: float = Field(gt=0)
    warnings: list[str] = Field(default_factory=list)


class DesignResult(_Model):
    status: Literal["ok", "no_grinding_needed", "infeasible"]
    mill: MillDesign | None = None
    cyclones: CycloneDesign | None = None
    project: Project | None = None
    achieved_p80_um: float | None = None
    circulating_load_percent: float | None = None
    cyclone_feed_solids_percent: float | None = None  # na simulação final, com Plitt
    specific_energy_kwh_t: float | None = None
    bond_check_kwh_t: float | None = None
    diagnosis: list[str] = Field(default_factory=list)
    missing_data: list[str] = Field(default_factory=list)
    experimental: list[str] = Field(default_factory=list)
    # Configuração da busca para a memória de cálculo: semente, popsize, maxiter, faixas.
    search: dict[str, Any] = Field(default_factory=dict)
