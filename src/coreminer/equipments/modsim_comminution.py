"""Modelos de cominuição de R. P. King / MODSIM (Cap. 5).

Implementa HFMI (moinho de bolas Herbst-Fuerstenau), GMIL (moinho de bolas Austin
com 3 CSTRs em série e pós-classificação opcional), RODM (moinho de barras com
perfil de velocidade), SAGM (moinho SAG/AG Hoyer-Austin-King), CRSH/SHHD (britador
cônico padrão e short-head), JAW1 (britador de mandíbulas), GYRA (britador giratório)
e HPGR (prensa de rolos MODSIM de duas zonas com escala).
"""

from collections.abc import Mapping
from typing import Any, Literal

import numpy as np
from numpy.typing import NDArray
from pydantic import model_validator
from scipy.linalg import expm
from scipy.special import erfc

from coreminer.equipment import Equipment, EquipmentParams
from coreminer.equipments.iron_ore import Fraction, _unit
from coreminer.equipments.modsim_classification import _partition_value
from coreminer.stream import Stream

Vector = NDArray[np.float64]


def _austin_selection(size_m: Vector, a: float, alpha: float, mu_m: float, lam: float) -> Vector:
    """Função de seleção de Austin (AUSTINS em MILLMODS.FOR)."""
    c1 = 1.0 / (1.0 + (size_m / mu_m) ** lam)
    return a * ((size_m * 1000.0) ** alpha) * c1


def _austin_breakage_matrix(
    size_um: Vector, beta: float, gamma: float, delta: float, phi5: float
) -> Vector:
    """Matriz de quebra b[i, j] da função de Austin (HFMI / GMIL / RODM)."""
    n = len(size_um)
    b = np.zeros((n, n), dtype=np.float64)
    phi = np.minimum(1.0, phi5 * ((5000.0 / size_um) ** delta))
    for j in range(n - 1):
        for i in range(j + 1, n):
            r_up = size_um[i - 1] / size_um[j]
            r_lo = 0.0 if i == n - 1 else size_um[i] / size_um[j]
            b_up = phi[j] * (r_up**gamma) + (1.0 - phi[j]) * (r_up**beta)
            b_lo = phi[j] * (r_lo**gamma) + (1.0 - phi[j]) * (r_lo**beta)
            b[i, j] = max(b_up - b_lo, 0.0)
    return b


def _bond_crusher_power_kw(feed: Stream, product: Stream, work_index_kwh_t: float) -> float | None:
    """Potência estimada pela equação de Bond para britadores."""
    if feed.solids_total_tph <= 0:
        return None
    f80 = feed.grid.size_at_passing(feed.solids_by_size_tph, 0.8)
    p80 = product.grid.size_at_passing(product.solids_by_size_tph, 0.8)
    if f80 is None or p80 is None or p80 >= f80:
        return 0.0
    e_kwh_t = 10.0 * work_index_kwh_t * (1.0 / float(np.sqrt(p80)) - 1.0 / float(np.sqrt(f80)))
    return max(0.0, e_kwh_t * feed.solids_total_tph)


def _adjust_crossing_feed(feed: Stream, target_cum_passing: Vector) -> Stream:
    """Ajuste padrão de JAW1/GYRA: produto nunca mais grosso que a alimentação."""
    n = feed.grid.n_classes
    out = np.zeros_like(feed.solids_tph)
    for j in range(len(feed.species)):
        col = feed.solids_tph[:, j]
        tot = float(col.sum())
        if tot <= 0:
            continue
        # Passante acumulado no limite inferior de cada classe i (de baixo para cima)
        cum_feed = np.cumsum(col[::-1])[::-1] / tot
        # target_cum_passing[i] é a fração retida acumulada abaixo (passante em i-1 -> i)
        cum_adj = np.maximum(target_cum_passing, cum_feed)
        # Garante monotonicidade decrescente de i=0 (1.0) para i=n-1
        cum_adj[0] = 1.0
        for i in range(1, n):
            if cum_adj[i] > cum_adj[i - 1]:
                cum_adj[i] = cum_adj[i - 1]
        frac = np.empty(n, dtype=np.float64)
        frac[:-1] = np.clip(cum_adj[:-1] - cum_adj[1:], 0.0, 1.0)
        frac[-1] = np.clip(cum_adj[-1], 0.0, 1.0)
        s = float(frac.sum())
        if s > 0:
            frac /= s
        out[:, j] = frac * tot
    return Stream(feed.grid, feed.species, out, feed.water_tph)


# ---------------------------------------------------------------------------
# 1. HFMI — Moinho de bolas Herbst-Fuerstenau (MODSIM HFMI, King Ex. 10.3 & 10.4)
# ---------------------------------------------------------------------------
class HerbstFuerstenauMillParams(EquipmentParams):
    se1: float = _unit("Taxa de quebra específica em 1 mm (S_E1)", "t/kWh", gt=0)
    zeta1: float = _unit("Parâmetro linear de tamanho (ζ1)", "-")
    zeta2: float = _unit("Parâmetro quadrático de tamanho (ζ2)", "-")
    beta: float = _unit("Expoente grosso da função de quebra (β)", "-", gt=0)
    gamma: float = _unit("Expoente fino da função de quebra (γ)", "-", gt=0)
    delta: float = _unit("Dependência de φ com o tamanho (δ)", "-", default=0.0)
    phi5: Fraction = _unit("Fração de finos em 5 mm (φ5)", "-")
    power_kw: float = _unit("Potência líquida aplicada ao moinho", "kW", gt=0)


class HerbstFuerstenauMill(Equipment[HerbstFuerstenauMillParams]):
    """Moinho de bolas energético de Herbst-Fuerstenau (MODSIM HFMI, King §5.5)."""

    type_id = "grinding.ball_mill_hf"
    version = "1"
    name = "Moinho de bolas (Herbst-Fuerstenau / MODSIM HFMI)"
    inputs = ("feed",)
    outputs = ("product",)
    Params = HerbstFuerstenauMillParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {
            "se1": 0.60,
            "zeta1": 0.80,
            "zeta2": -0.312,
            "beta": 3.70,
            "gamma": 0.748,
            "delta": 0.0,
            "phi5": 0.72,
            "power_kw": 616.0,
        }

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        if feed.solids_total_tph <= 0:
            return {"product": feed}
        n = feed.grid.n_classes
        d_um = feed.grid.representative_um
        d_mm = d_um * 1e-3
        ln_d = np.log(d_mm)
        s_e = np.maximum(p.se1 * np.exp(p.zeta1 * ln_d + p.zeta2 * (ln_d**2)), 0.0)
        s_tau = s_e * (p.power_kw / feed.solids_total_tph)
        s_tau[-1] = 0.0

        b_mat = _austin_breakage_matrix(d_um, p.beta, p.gamma, p.delta, p.phi5)
        prod = feed.solids_tph / (1.0 + s_tau[:, None])
        for i in range(1, n):
            denom = 1.0 + s_tau[i]
            contrib = ((s_tau[:i] * b_mat[i, :i]) / denom)[:, None] * prod[:i, :]
            prod[i, :] += contrib.sum(axis=0)
        return {
            "product": Stream(feed.grid, feed.species, np.clip(prod, 0.0, None), feed.water_tph)
        }

    def indicators(self, inputs: Mapping[str, Stream]) -> dict[str, float]:
        feed, p = inputs["feed"], self.params
        if feed.solids_total_tph <= 0:
            return {}
        out = self._calculate(inputs)["product"]
        ind: dict[str, float] = {
            "Energia específica (kWh/t)": p.power_kw / feed.solids_total_tph,
            "Potência (kW)": p.power_kw,
        }
        f80 = feed.grid.size_at_passing(feed.solids_by_size_tph, 0.8)
        p80 = out.grid.size_at_passing(out.solids_by_size_tph, 0.8)
        if f80 is not None:
            ind["F80 (µm)"] = f80
        if p80 is not None:
            ind["P80 (µm)"] = p80
        return ind


# ---------------------------------------------------------------------------
# 2. GMIL — Moinho de bolas Austin com 3 CSTRs em série (MODSIM GMIL, King Ex. 10.6)
# ---------------------------------------------------------------------------
class AustinBallMillParams(EquipmentParams):
    residence_min: float = _unit("Tempo de residência médio no moinho (τ)", "min", gt=0)
    a_per_min: float = _unit("Taxa específica de quebra a 1 mm (S1)", "1/min", gt=0)
    alpha: float = _unit("Expoente de tamanho da seleção (α)", "-", gt=0)
    mu_mm: float = _unit("Tamanho de máximo da seleção (μ)", "mm", gt=0)
    lambda_sel: float = _unit("Expoente de queda para grossos (Λ)", "-", ge=0)
    beta: float = _unit("Expoente grosso da quebra (β)", "-", gt=0)
    gamma: float = _unit("Expoente fino da quebra (γ)", "-", gt=0)
    delta: float = _unit("Dependência de φ com o tamanho (δ)", "-", default=0.0)
    phi5: Fraction = _unit("Fração de finos em 5 mm (φ5)", "-")
    allow_overfilling: bool = _unit(
        "Aplicar penalidade de sobre-enchimento (overfilling)", "-", default=False
    )
    grate_model: Literal["none", "logistic", "rosin_rammler", "lynch"] = _unit(
        "Modelo de pós-classificação na grelha de descarga", "-", default="none"
    )
    grate_d50_um: float = _unit(
        "Tamanho de corte d50 da grelha de descarga", "µm", default=1000.0, gt=0
    )
    grate_si: float = _unit(
        "Índice de nitidez SI da grelha de descarga", "-", default=0.6, gt=0, lt=1
    )


class AustinBallMill(Equipment[AustinBallMillParams]):
    """Moinho de bolas Austin com 3 reatores perfeitamente misturados (MODSIM GMIL, King §5.6)."""

    type_id = "grinding.ball_mill_austin"
    version = "1"
    name = "Moinho de bolas 3-CSTR (Austin / MODSIM GMIL)"
    inputs = ("feed",)
    outputs = ("product",)
    Params = AustinBallMillParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {
            "residence_min": 4.0,
            "a_per_min": 1.441,
            "alpha": 1.213,
            "mu_mm": 5.46,
            "lambda_sel": 5.06,
            "beta": 0.50,
            "gamma": 1.329,
            "delta": 0.0,
            "phi5": 0.599,
            "allow_overfilling": False,
            "grate_model": "none",
            "grate_d50_um": 1000.0,
            "grate_si": 0.60,
        }

    @staticmethod
    def _pmmill(solids: Vector, s_vec: Vector, b_mat: Vector, tau: float) -> Vector:
        """Um estágio perfeitamente misturado (PMMILL em MILLMODS.FOR)."""
        n = solids.shape[0]
        out = solids.copy()
        for i in range(n - 1):
            st = s_vec[i] * tau
            out[i, :] /= 1.0 + st
            broken = st * out[i, :]
            out[i + 1 :, :] += b_mat[i + 1 :, i][:, None] * broken[None, :]
        return out

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        if feed.solids_total_tph <= 0:
            return {"product": feed}
        d_um = feed.grid.representative_um
        s_vec = _austin_selection(d_um * 1e-6, p.a_per_min, p.alpha, p.mu_mm * 1e-3, p.lambda_sel)
        s_vec[-1] = 0.0
        if p.allow_overfilling:
            tmsf_kg_s = feed.solids_total_tph / 3.6
            u_fill = 1.3 * ((tmsf_kg_s / 105.5) ** 0.5) if tmsf_kg_s > 105.5 else 1.3
            s_vec *= float(np.exp(-1.32 * (u_fill - 1.3)))
        b_mat = _austin_breakage_matrix(d_um, p.beta, p.gamma, p.delta, p.phi5)

        # Três CSTRs em série com frações exatas de GMIL.FOR: 0.0137, 0.2123, 0.7740
        s1 = self._pmmill(feed.solids_tph, s_vec, b_mat, 0.0137 * p.residence_min)
        s2 = self._pmmill(s1, s_vec, b_mat, 0.2123 * p.residence_min)

        tau3 = 0.7740 * p.residence_min
        if p.grate_model == "none":
            out = self._pmmill(s2, s_vec, b_mat, tau3)
        else:
            si = p.grate_si
            if p.grate_model == "lynch":
                clambda = 1.099 * (1.0 + si) / (1.0 - si)
            elif p.grate_model == "rosin_rammler":
                clambda = -1.5725 / float(np.log(si))
            else:
                clambda = -2.1972 / float(np.log(si))
            ci = _partition_value(d_um / p.grate_d50_um, clambda, p.grate_model)
            ci[-1] = 0.0
            n = s2.shape[0]
            tau_prime = tau3
            out = s2.copy()
            for _ in range(30):
                # Solução exata do 3º estágio com reciclo interno ci:
                # (1 + S_i * tau' - c_i) * m_i = s2_i + sum_{j<i} b_ij * S_j * tau' * m_j
                hold = s2.copy()
                for i in range(n):
                    st = s_vec[i] * tau_prime
                    hold[i, :] /= max(1.0 + st - ci[i], 1e-9)
                    if i < n - 1:
                        broken = st * hold[i, :]
                        hold[i + 1 :, :] += b_mat[i + 1 :, i][:, None] * broken[None, :]
                rec = hold * ci[:, None]
                out = hold - rec
                new_tau = tau3 / (1.0 + float(rec.sum()) / feed.solids_total_tph)
                if abs(new_tau - tau_prime) / max(tau_prime, 1e-12) <= 1e-4:
                    break
                tau_prime = new_tau

        return {"product": Stream(feed.grid, feed.species, np.clip(out, 0.0, None), feed.water_tph)}

    def indicators(self, inputs: Mapping[str, Stream]) -> dict[str, float]:
        feed = inputs["feed"]
        if feed.solids_total_tph <= 0:
            return {}
        out = self._calculate(inputs)["product"]
        ind: dict[str, float] = {"Residência total (min)": self.params.residence_min}
        p80 = out.grid.size_at_passing(out.solids_by_size_tph, 0.8)
        if p80 is not None:
            ind["P80 (µm)"] = p80
        return ind


# ---------------------------------------------------------------------------
# 3. RODM — Moinho de barras plug-flow (MODSIM RODM, King §5.7 / Ex. 10.4)
# ---------------------------------------------------------------------------
class RodMillParams(EquipmentParams):
    alpha: float = _unit("Expoente de tamanho da seleção (α)", "-", gt=0)
    beta: float = _unit("Expoente grosso da quebra (β)", "-", gt=0)
    gamma: float = _unit("Expoente fino da quebra (γ)", "-", gt=0)
    delta: float = _unit("Dependência de φ com o tamanho (δ)", "-", default=0.0)
    a_per_min: float = _unit("Taxa específica de quebra a 1 mm (A)", "1/min", gt=0)
    phi5: Fraction = _unit("Fração de finos (φ1)", "-")
    residence_min: float = _unit("Tempo de residência nominal (τ)", "min", gt=0)
    mu_mm: float = _unit("Tamanho de máximo da seleção (μ)", "mm", gt=0)
    lambda_sel: float = _unit("Expoente de queda para grossos (Λ)", "-", ge=0)
    velocity_coeff: float = _unit(
        "Coeficiente de redução de velocidade axial com o tamanho (c)", "1/mm", default=0.11, ge=0
    )


class RodMill(Equipment[RodMillParams]):
    """Moinho de barras em escoamento pistão com perfil de velocidade (MODSIM RODM, King §5.7)."""

    type_id = "grinding.rod_mill"
    version = "1"
    name = "Moinho de barras (MODSIM RODM)"
    inputs = ("feed",)
    outputs = ("product",)
    Params = RodMillParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {
            "alpha": 0.589,
            "beta": 3.696,
            "gamma": 1.481,
            "delta": 0.0,
            "a_per_min": 1.233,
            "phi5": 0.242,
            "residence_min": 4.46,
            "mu_mm": 1.398,
            "lambda_sel": 0.736,
            "velocity_coeff": 0.11,
        }

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        if feed.solids_total_tph <= 0:
            return {"product": feed}
        n = feed.grid.n_classes
        d_um = feed.grid.representative_um
        d_m = d_um * 1e-6
        d_mm = d_um * 1e-3
        vel = 0.9 * np.exp(-p.velocity_coeff * d_mm) + 0.1
        s_eff = _austin_selection(d_m, p.a_per_min, p.alpha, p.mu_mm * 1e-3, p.lambda_sel) / vel
        s_eff[-1] = 0.0
        b_mat = _austin_breakage_matrix(d_um, p.beta, p.gamma, p.delta, p.phi5)
        # Solução exata de dM/dt = (B - I) diag(S_eff) M (equivalente a Reid sem singularidade)
        gen = (b_mat - np.eye(n)) @ np.diag(s_eff) * p.residence_min
        out = expm(gen) @ feed.solids_tph
        return {"product": Stream(feed.grid, feed.species, np.clip(out, 0.0, None), feed.water_tph)}

    def indicators(self, inputs: Mapping[str, Stream]) -> dict[str, float]:
        feed = inputs["feed"]
        if feed.solids_total_tph <= 0:
            return {}
        out = self._calculate(inputs)["product"]
        ind: dict[str, float] = {"Residência nominal (min)": self.params.residence_min}
        p80 = out.grid.size_at_passing(out.solids_by_size_tph, 0.8)
        if p80 is not None:
            ind["P80 (µm)"] = p80
        return ind


# ---------------------------------------------------------------------------
# 4. SAGM — Moinho SAG / Autógeno (MODSIM SAGM, Hoyer-Austin-King, King §5.8)
# ---------------------------------------------------------------------------
class SagMillParams(EquipmentParams):
    a_per_min: float = _unit("Taxa de seleção de Austin no moinho teste (A)", "1/min", gt=0)
    alpha: float = _unit("Expoente de tamanho da seleção (α)", "-", gt=0)
    mu_test_mm: float = _unit("Parâmetro μ de Austin no moinho teste", "mm", gt=0)
    lambda_sel: float = _unit("Expoente Λ da seleção de Austin", "-", gt=0)
    jk_a: float = _unit("Parâmetro JKMRC A (t10 máximo em %)", "%", gt=0, le=100)
    jk_b: float = _unit("Parâmetro JKMRC b (sensibilidade energética)", "t/kWh", gt=0)
    attrition_da_mm: float = _unit("Tamanho característico de atrição (da)", "mm", gt=0)
    ta_abrasion: float = _unit("Parâmetro de abrasão JKMRC (ta)", "-", gt=0)
    mill_diameter_m: float = _unit("Diâmetro interno do moinho (Dm)", "m", gt=0)
    belly_length_m: float = _unit("Comprimento cilíndrico (belly)", "m", gt=0)
    centerline_length_m: float = _unit("Comprimento na linha de centro", "m", gt=0)
    trunnion_diameter_m: float = _unit("Diâmetro do munhão de alimentação (Dt)", "m", gt=0)
    total_fill_pct: float = _unit("Enchimento total de carga (Jt)", "%", gt=0, lt=60)
    ball_fill_pct: float = _unit("Enchimento de bolas de aço (Jb)", "%", ge=0, lt=50)
    ball_size_mm: float = _unit("Diâmetro das bolas de aço", "mm", gt=0)
    critical_speed_pct: float = _unit("Velocidade (% da crítica)", "%", gt=30, lt=95)
    grate_size_mm: float = _unit("Abertura da grelha de descarga", "mm", gt=0)
    e_min_inf_j_kg: float = _unit(
        "Energia mínima de fratura para partículas grandes (E_min,∞)", "J/kg", default=20.0, gt=0
    )
    dp0_mm: float = _unit("Tamanho característico de resistência (dp0)", "mm", default=2.0, gt=0)
    phi_tavares: float = _unit("Expoente de Tavares-King (φ)", "-", default=1.5, gt=0)

    @model_validator(mode="after")
    def _geometry_valid(self) -> "SagMillParams":
        if self.ball_fill_pct > self.total_fill_pct:
            raise ValueError("Enchimento de bolas (Jb) não pode exceder enchimento total (Jt)")
        if self.trunnion_diameter_m >= self.mill_diameter_m:
            raise ValueError("Diâmetro do munhão deve ser menor que o diâmetro do moinho")
        if self.centerline_length_m < self.belly_length_m:
            raise ValueError("Comprimento na linha de centro deve ser ≥ comprimento cilíndrico")
        return self


class SagMill(Equipment[SagMillParams]):
    """Moinho SAG/AG pelo balanço populacional Hoyer-Austin-King (MODSIM SAGM, King §5.8)."""

    type_id = "grinding.sag_mill"
    version = "1"
    name = "Moinho SAG / Autógeno (MODSIM SAGM)"
    inputs = ("feed",)
    outputs = ("product",)
    Params = SagMillParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {
            "a_per_min": 0.8,
            "alpha": 1.0,
            "mu_test_mm": 2.5,
            "lambda_sel": 3.0,
            "jk_a": 65.0,
            "jk_b": 0.65,
            "attrition_da_mm": 0.5,
            "ta_abrasion": 0.5,
            "mill_diameter_m": 8.0,
            "belly_length_m": 4.0,
            "centerline_length_m": 5.0,
            "trunnion_diameter_m": 2.0,
            "total_fill_pct": 28.0,
            "ball_fill_pct": 10.0,
            "ball_size_mm": 125.0,
            "critical_speed_pct": 75.0,
            "grate_size_mm": 15.0,
            "e_min_inf_j_kg": 20.0,
            "dp0_mm": 2.0,
            "phi_tavares": 1.5,
        }

    def _compute(self, feed: Stream) -> tuple[Stream, dict[str, float]]:
        p = self.params
        n = feed.grid.n_classes
        sizes_m = feed.grid.representative_um * 1e-6
        meshes_m = np.array(feed.grid.apertures_um, dtype=np.float64) * 1e-6
        grate_m = p.grate_size_mm * 1e-3

        tmsf = feed.solids_total_tph / 3.6  # kg/s
        wtr = feed.water_tph / 3.6  # kg/s
        rho_o = (feed.solids_density_t_m3 or 3.0) * 1000.0
        rho_b = 7800.0
        jt = 0.01 * p.total_fill_pct
        jb = 0.01 * p.ball_fill_pct
        e_void = 0.40
        u_slurry = 1.0
        phi_c = 0.01 * p.critical_speed_pct

        phi_v = (tmsf / rho_o) / max(tmsf / rho_o + wtr / 1000.0, 1e-12)
        rho_c = (
            jb * (1.0 - e_void) * rho_b
            + (jt - jb) * (1.0 - e_void) * rho_o
            + jt * u_slurry * e_void * (phi_v * rho_o + (1.0 - phi_v) * 1000.0)
        ) / jt

        cone_len = 0.5 * (p.centerline_length_m - p.belly_length_m)
        cone_morrell = 0.5 * (p.centerline_length_m + p.belly_length_m)
        no_load_w = (
            1000.0
            * 1.68
            * (p.mill_diameter_m**2.05)
            * ((phi_c * (0.667 * cone_morrell + p.belly_length_m)) ** 0.82)
        )
        # Morrell (1996) net power
        omega_m = 2.0 * (2.9863 * phi_c - 2.2129 * phi_c**2 - 0.49267)
        alpha_m = jt * (omega_m - jt) / max(omega_m**2, 1e-9)
        phi_max = 0.954 - 0.135 * jt
        delta_m = phi_c * (1.0 - (1.0 - phi_max) * float(np.exp(-19.42 * (phi_max - phi_c))))
        eff_len = p.belly_length_m * (
            1.0 + 2.28 * jt * (1.0 - jt) * cone_morrell / p.belly_length_m
        )
        power_morrell_w = 9.10 * (p.mill_diameter_m**2.5) * eff_len * rho_c * alpha_m * delta_m
        # Austin (1990) net power
        delta_a = phi_c * (1.0 - 0.1 / (2.0 ** (9.0 - 10.0 * phi_c)))
        alpha_a = jt * (1.0 - 1.03 * jt)
        power_austin_w = (
            10.6 * (p.mill_diameter_m**2.5) * p.belly_length_m * rho_c * alpha_a * delta_a
        )
        if jt < 0.5 and cone_len > 0:
            ws = 0.625 / (0.5 - jt)
            f3 = (
                cone_len
                / (p.belly_length_m * (1.0 - p.trunnion_diameter_m / p.mill_diameter_m))
                * (ws**0.1 - ws**-4)
                * 0.092
                / max(alpha_a, 1e-9)
            )
            power_austin_w *= 1.0 + f3
        net_power_kw = max(power_austin_w, 0.0) / 1000.0
        ecs_kwh_t = net_power_kw / feed.solids_total_tph

        # Volume interno e tempo de residência
        ratio_l = p.centerline_length_m / p.belly_length_m
        dt_dm = p.trunnion_diameter_m / p.mill_diameter_m
        vm = (
            0.25
            * np.pi
            * (p.mill_diameter_m**2)
            * p.belly_length_m
            * (1.0 + 0.6667 * (ratio_l - 1.0) * (1.0 - dt_dm**3) / (1.0 - dt_dm))
        )
        mill_load_kg = (jt * u_slurry * e_void * phi_v + (jt - jb) * (1.0 - e_void)) * rho_o * vm
        tau_s = mill_load_kg / tmsf

        # Fatores de escala de Austin (referência: DmT=0.6 m, FillT=0.3, PhiCT=0.7, DbT=0.05 m)
        dm_t, fill_t, phic_t, db_t = 0.6, 0.30, 0.70, 0.05
        delta_s = 0.2 if p.mill_diameter_m >= 3.81 else 0.0
        c2 = ((p.mill_diameter_m / dm_t) ** 0.5) * ((3.81 / p.mill_diameter_m) ** delta_s)
        c3 = (1.0 + 6.6 * (fill_t**2.3)) / (1.0 + 6.6 * (jt**2.3))
        c4 = (
            (phi_c - 0.1)
            / (phic_t - 0.1)
            * (1.0 + float(np.exp(15.7 * (phic_t - 0.94))))
            / (1.0 + float(np.exp(15.7 * (phi_c - 0.94))))
        )

        # Taxas de auto-quebra (Tavares-King) e atrição
        a_sec = p.a_per_min / 60.0
        mu_t = p.mu_test_mm * 1e-3
        ball_m = p.ball_size_mm * 1e-3
        da_m = p.attrition_da_mm * 1e-3
        kappa = 0.1 * p.ta_abrasion / (3.0 * 600.0)
        sigma_i = 0.957
        freq = phi_c * (0.705 / float(np.sqrt(p.mill_diameter_m)))
        e_drop = 9.81 * 0.2 * p.mill_diameter_m
        dp0_m = p.dp0_mm * 1e-3

        classi = 1.0 - np.exp(-np.minimum(0.693 * ((sizes_m / grate_m) ** 6), 50.0))
        classi[-1] = 0.0
        self_sel = np.zeros(n, dtype=np.float64)
        gamma_i = np.zeros(n, dtype=np.float64)
        for i in range(n - 1):
            e50 = p.e_min_inf_j_kg * ((1.0 + dp0_m / sizes_m[i]) ** p.phi_tavares)
            x_prob = float(np.log(e_drop / e50)) / 0.662
            proba = float(1.0 - 0.5 * erfc(x_prob / np.sqrt(2.0)))
            self_sel[i] = freq * proba
            gamma_i[i] = 3.0 * kappa

        # Matrizes de quebra pré-calculadas (normalizadas para conservação exata de massa)
        ajk = 0.01 * p.jk_a
        bjk = p.jk_b
        t10_impact = ajk * (1.0 - float(np.exp(-bjk * ecs_kwh_t)))
        t10_self = ajk * (1.0 - float(np.exp(-bjk * (2.725e-3 * 0.3 * p.mill_diameter_m))))

        def _tn1(t10: float, rindex: float) -> float:
            if rindex <= 1.0:
                return 1.0
            return float(1.0 - (1.0 - t10) ** ((9.0 / (rindex - 1.0)) ** 0.9))

        def _attr_cum(mesh_x: float, parent_x: float) -> float:
            upper = min(da_m, parent_x)
            return 1.0 if mesh_x >= upper else float((mesh_x / upper) ** 0.67)

        a_mat = np.zeros((n, n), dtype=np.float64)
        b_mat = np.zeros((n, n), dtype=np.float64)
        c_mat = np.zeros((n, n), dtype=np.float64)
        for j in range(n - 1):
            parent_mesh = meshes_m[j] if j < len(meshes_m) else sizes_m[j]
            for i in range(j + 1, n):
                m_up = meshes_m[i - 1]
                m_lo = meshes_m[i] if i < n - 1 else 0.0
                a_up = 1.0 if i == j + 1 else _attr_cum(m_up, parent_mesh)
                a_lo = 0.0 if i == n - 1 else _attr_cum(m_lo, parent_mesh)
                a_mat[i, j] = max(a_up - a_lo, 0.0)

                r_up = sizes_m[j] / sizes_m[i - 1]
                b_up = 1.0 if i == j + 1 else _tn1(t10_impact, r_up)
                b_lo = 0.0 if i == n - 1 else _tn1(t10_impact, sizes_m[j] / sizes_m[i])
                b_mat[i, j] = max(b_up - b_lo, 0.0)

                c_up = 1.0 if i == j + 1 else _tn1(t10_self, r_up)
                c_lo = 0.0 if i == n - 1 else _tn1(t10_self, sizes_m[j] / sizes_m[i])
                c_mat[i, j] = max(c_up - c_lo, 0.0)

        # Iteração no reciclo interno da grelha
        out_hold = feed.solids_tph / 3.6
        prod_kg_s = out_hold.copy()
        tau_prime = tau_s
        recycle_prev = 0.0

        for _ in range(80):
            # Distribuição de pebbles (media >= grate_m)
            pebble_mask = sizes_m >= grate_m
            pebble_by_size = out_hold.sum(axis=1) * pebble_mask
            tot_media = float(pebble_by_size.sum())
            media_frac = pebble_by_size / tot_media if tot_media > 0 else np.zeros(n)

            recycle = 0.0
            new_hold = np.zeros_like(out_hold)
            for m_sp, sp in enumerate(feed.species):
                dr = (sp.density_t_m3 * 1000.0) / rho_b
                sel = np.zeros(n, dtype=np.float64)
                for i in range(n - 1):
                    dpi = sizes_m[i]
                    # Seleção por pebbles
                    term_med = 0.0
                    if tot_media > 0:
                        for k in range(n):
                            if pebble_mask[k] and media_frac[k] > 0:
                                c1_m = ((p.mill_diameter_m / dm_t) ** 0.2) * (
                                    (sizes_m[k] / db_t) ** 0.5
                                )
                                mu_m = mu_t * dr * c1_m
                                term_med += (media_frac[k] * (db_t / sizes_m[k])) / (
                                    1.0 + (dpi / mu_m) ** p.lambda_sel
                                )
                    ws1 = a_sec * ((dpi / 0.001) ** p.alpha) * term_med
                    # Seleção por bolas de aço
                    c1_b = ((p.mill_diameter_m / dm_t) ** 0.2) * ((ball_m / db_t) ** 0.5)
                    mu_b = mu_t * c1_b
                    ws2 = (
                        a_sec
                        * ((dpi / 0.001) ** p.alpha)
                        * (db_t / ball_m)
                        / (1.0 + (dpi / mu_b) ** p.lambda_sel)
                    )
                    sel[i] = c2 * c3 * c4 * (((jt - jb) * ws1 * dr + jb * ws2) / jt)

                zeta = sigma_i * gamma_i * tau_prime
                zeta[-1] = 0.0
                for i in range(n):
                    xii = (sel[i] + self_sel[i] + gamma_i[i]) * tau_prime
                    acc = float(feed.solids_tph[i, m_sp]) / 3.6
                    if i > 0:
                        del_ij = (
                            gamma_i[:i] * a_mat[i, :i]
                            + sel[:i] * b_mat[i, :i]
                            + self_sel[:i] * c_mat[i, :i]
                        ) * tau_prime
                        acc += float(np.dot(del_ij, new_hold[:i, m_sp]))
                        acc += float(zeta[i - 1] * new_hold[i - 1, m_sp])
                    denom = max(1.0 + zeta[i] + xii - classi[i], 1e-9)
                    new_hold[i, m_sp] = acc / denom
                    recycle += float(classi[i] * new_hold[i, m_sp])
                    prod_kg_s[i, m_sp] = (1.0 - classi[i]) * new_hold[i, m_sp]

            out_hold = new_hold
            if recycle <= 1e-12 or abs(recycle - recycle_prev) / max(recycle, 1e-12) <= 1e-4:
                break
            tau_prime = tau_s * tmsf / (tmsf + recycle)
            recycle_prev = recycle

        prod_tph = np.clip(prod_kg_s * 3.6, 0.0, None)
        out_stream = Stream(feed.grid, feed.species, prod_tph, feed.water_tph)
        ind = {
            "Potência líquida Austin (kW)": net_power_kw,
            "Potência líquida Morrell (kW)": max(power_morrell_w, 0.0) / 1000.0,
            "Potência em vazio (kW)": no_load_w / 1000.0,
            "Energia específica (kWh/t)": ecs_kwh_t,
            "Tempo de residência (min)": tau_s / 60.0,
            "Carga de minério (t)": mill_load_kg / 1000.0,
        }
        return out_stream, ind

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed = inputs["feed"]
        if feed.solids_total_tph <= 0:
            return {"product": feed}
        out, _ = self._compute(feed)
        return {"product": out}

    def indicators(self, inputs: Mapping[str, Stream]) -> dict[str, float]:
        feed = inputs["feed"]
        if feed.solids_total_tph <= 0:
            return {}
        _, ind = self._compute(feed)
        return ind


# ---------------------------------------------------------------------------
# 5. CRSH / SHHD — Britador cônico padrão e short-head (MODSIM CRSH / SHHD)
# ---------------------------------------------------------------------------
class ModsimConeCrusherParams(EquipmentParams):
    crusher_type: Literal["standard", "short_head"] = _unit(
        "Tipo de britador cônico (standard = CRSH, short_head = SHHD)", "-", default="standard"
    )
    css_m: float = _unit("Abertura na posição fechada (CSS)", "m", gt=0)
    fines_fraction: Fraction = _unit("Proporção de finos gerados na quebra (K)", "-")
    work_index_kwh_t: float = _unit(
        "Índice de trabalho de impacto (Wi)", "kWh/t", default=15.0, gt=0
    )
    k1_factor: float = _unit("Fator para parâmetro de classificação K1/CSS", "-", default=0.8, gt=0)
    k2_factor: float = _unit("Fator para parâmetro de classificação K2/CSS", "-", default=1.7, gt=0)

    @model_validator(mode="after")
    def _k_ordered(self) -> "ModsimConeCrusherParams":
        k1 = self.k1_factor * self.css_m
        k2 = self.k2_factor * self.css_m + (0.004826 if self.crusher_type == "short_head" else 0.0)
        if k1 >= k2:
            raise ValueError("K1 deve ser menor que K2")
        return self


class ModsimConeCrusher(Equipment[ModsimConeCrusherParams]):
    """Britador cônico Whiten/Karra parametrizado por CSS (MODSIM CRSH e SHHD)."""

    type_id = "comminution.cone_crusher"
    version = "1"
    name = "Britador cônico (MODSIM CRSH/SHHD)"
    inputs = ("feed",)
    outputs = ("product",)
    Params = ModsimConeCrusherParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {
            "crusher_type": "standard",
            "css_m": 0.001,
            "fines_fraction": 0.30,
            "work_index_kwh_t": 15.0,
            "k1_factor": 0.8,
            "k2_factor": 1.7,
        }

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        if feed.solids_total_tph <= 0:
            return {"product": feed}
        n = feed.grid.n_classes
        sizes = feed.grid.representative_um * 1e-6
        k1 = p.k1_factor * p.css_m
        if p.crusher_type == "standard":
            k2, k3, n_exp, m_exp = p.k2_factor * p.css_m, 1.0, 4.5, 0.5
        else:
            k2, k3, n_exp, m_exp = p.k2_factor * p.css_m + 0.004826, 2.0, 2.475, 0.518
        kk = p.fines_fraction

        out1 = np.zeros_like(feed.solids_tph)
        out2 = np.zeros_like(feed.solids_tph)
        for i in range(n):
            if i == n - 1 or sizes[i] < k1:
                c = 0.0
            elif sizes[i] < k2:
                c = 1.0 - float(((sizes[i] - k2) / (k1 - k2)) ** k3)
            else:
                c = 1.0
            ws1 = float(np.sqrt(sizes[i] * sizes[i + 1])) if i < n - 1 else 0.0
            ws = float(np.sqrt(sizes[i - 1] * sizes[i])) if i > 0 else float(sizes[0])

            w = feed.solids_tph[i, :].copy()
            for ll in range(i):
                b1 = (1.0 - kk) * ((ws1 / sizes[ll]) ** n_exp) + kk * ((ws1 / sizes[ll]) ** m_exp)
                b_val = (
                    (1.0 - kk) * ((ws / sizes[ll]) ** n_exp) + kk * ((ws / sizes[ll]) ** m_exp) - b1
                )
                w += b_val * out2[ll, :]
            bii = 1.0 - (1.0 - kk) * ((ws1 / sizes[i]) ** n_exp) - kk * ((ws1 / sizes[i]) ** m_exp)
            w /= max(1.0 - bii * c, 1e-9)
            out2[i, :] = w * c
            out1[i, :] = w * (1.0 - c)
        return {
            "product": Stream(feed.grid, feed.species, np.clip(out1, 0.0, None), feed.water_tph)
        }

    def indicators(self, inputs: Mapping[str, Stream]) -> dict[str, float]:
        feed = inputs["feed"]
        if feed.solids_total_tph <= 0:
            return {}
        prod = self._calculate(inputs)["product"]
        pwr = _bond_crusher_power_kw(feed, prod, self.params.work_index_kwh_t)
        return {"Potência de Bond (kW)": pwr} if pwr is not None else {}


# ---------------------------------------------------------------------------
# 6. JAW1 — Britador de mandíbulas (MODSIM JAW1, Nordberg)
# ---------------------------------------------------------------------------
class JawCrusherParams(EquipmentParams):
    oss_m: float = _unit("Abertura na posição aberta (OSS)", "m", gt=0)
    work_index_kwh_t: float = _unit(
        "Índice de trabalho de impacto (Wi)", "kWh/t", default=15.0, gt=0
    )


class JawCrusher(Equipment[JawCrusherParams]):
    """Britador de mandíbulas com curva padrão Nordberg (MODSIM JAW1)."""

    type_id = "comminution.jaw_crusher"
    version = "1"
    name = "Britador de mandíbulas (MODSIM JAW1)"
    inputs = ("feed",)
    outputs = ("product",)
    Params = JawCrusherParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {"oss_m": 0.002, "work_index_kwh_t": 15.0}

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        if feed.solids_total_tph <= 0:
            return {"product": feed}
        n = feed.grid.n_classes
        sizes = feed.grid.representative_um * 1e-6
        y_vals = np.zeros(n, dtype=np.float64)
        for i in range(n - 1):
            ws = float(np.sqrt(sizes[i] * sizes[i + 1])) / p.oss_m
            an, ak = (0.9756, 0.81) if ws <= 0.4073 else (1.435, 0.65)
            ws1 = (ws / ak) ** an
            y_vals[i] = 1.0 - float(np.exp(-ws1)) if ws1 < 10.0 else 1.0
        # Cumulativo passante no limite superior de cada classe i (y_prev[0] = 1.0)
        cum_target = np.empty(n, dtype=np.float64)
        cum_target[0] = 1.0
        cum_target[1:] = y_vals[:-1]
        return {"product": _adjust_crossing_feed(feed, cum_target)}

    def indicators(self, inputs: Mapping[str, Stream]) -> dict[str, float]:
        feed = inputs["feed"]
        if feed.solids_total_tph <= 0:
            return {}
        prod = self._calculate(inputs)["product"]
        pwr = _bond_crusher_power_kw(feed, prod, self.params.work_index_kwh_t)
        return {"Potência de Bond (kW)": pwr} if pwr is not None else {}


# ---------------------------------------------------------------------------
# 7. GYRA — Britador giratório (MODSIM GYRA, Nordberg)
# ---------------------------------------------------------------------------
class GyratoryCrusherParams(EquipmentParams):
    oss_m: float = _unit("Abertura na posição aberta (OSS)", "m", gt=0)
    product_type: float = _unit(
        "Tipo de produto (fração passante em OSS, típico 0,70–0,90)",
        "-",
        default=0.80,
        gt=0.1,
        lt=0.99,
    )
    work_index_kwh_t: float = _unit(
        "Índice de trabalho de impacto (Wi)", "kWh/t", default=15.0, gt=0
    )


class GyratoryCrusher(Equipment[GyratoryCrusherParams]):
    """Britador giratório com curva padrão Nordberg (MODSIM GYRA)."""

    type_id = "comminution.gyratory_crusher"
    version = "1"
    name = "Britador giratório (MODSIM GYRA)"
    inputs = ("feed",)
    outputs = ("product",)
    Params = GyratoryCrusherParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {"oss_m": 0.002, "product_type": 0.80, "work_index_kwh_t": 15.0}

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        if feed.solids_total_tph <= 0:
            return {"product": feed}
        n = feed.grid.n_classes
        sizes = feed.grid.representative_um * 1e-6
        un, ln_exp = 1.5, 0.85
        uk = float(np.log(1.0 / (1.0 - p.product_type))) ** (-1.0 / un)
        pb = 1.0 - float(np.exp(-((0.5 / uk) ** un)))
        lk = 0.5 * (float(np.log(1.0 / (1.0 - pb))) ** (-1.0 / ln_exp))

        y_vals = np.zeros(n, dtype=np.float64)
        for i in range(n - 1):
            ws = float(np.sqrt(sizes[i] * sizes[i + 1])) / p.oss_m
            an, ak = (un, uk) if ws >= 0.5 else (ln_exp, lk)
            ws1 = (ws / ak) ** an
            y_vals[i] = 1.0 - float(np.exp(-ws1)) if ws1 < 10.0 else 1.0
        cum_target = np.empty(n, dtype=np.float64)
        cum_target[0] = 1.0
        cum_target[1:] = y_vals[:-1]
        return {"product": _adjust_crossing_feed(feed, cum_target)}

    def indicators(self, inputs: Mapping[str, Stream]) -> dict[str, float]:
        feed = inputs["feed"]
        if feed.solids_total_tph <= 0:
            return {}
        prod = self._calculate(inputs)["product"]
        pwr = _bond_crusher_power_kw(feed, prod, self.params.work_index_kwh_t)
        return {"Potência de Bond (kW)": pwr} if pwr is not None else {}


# ---------------------------------------------------------------------------
# 8. HPGR — Prensa de rolos de alta pressão MODSIM (Torres-Casali / Schneider)
# ---------------------------------------------------------------------------
class ModsimHpgrParams(EquipmentParams):
    roll_diameter_m: float = _unit("Diâmetro dos rolos de produção (D)", "m", gt=0)
    roll_width_m: float = _unit("Comprimento/largura dos rolos (L)", "m", gt=0)
    roll_speed_m_s: float = _unit("Velocidade periférica dos rolos (u)", "m/s", gt=0)
    grinding_pressure_mpa: float = _unit("Pressão específica de moagem (Fsp)", "N/mm²", gt=0)
    critical_nip_angle_deg: float = _unit("Ângulo crítico de agarre (αc)", "°", gt=0, lt=30)
    mu_nip: float = _unit("Parâmetro μ da seleção de pré-britagem (nipping)", "-", gt=0)
    lambda_nip: float = _unit("Expoente λ da seleção de pré-britagem", "-", gt=0)
    kappa_ref: float = _unit("Parâmetro κ de referência da zona de compressão", "mm·N/mm²", gt=0)
    alpha_comp: float = _unit("Inclinação α da seleção na zona de compressão", "-", gt=0)
    phi: Fraction = _unit("Quebra pré-britagem: φ", "-")
    gamma: float = _unit("Quebra pré-britagem: γ", "-", gt=0)
    beta: float = _unit("Quebra pré-britagem: β", "-", gt=0)
    phi_comp: Fraction = _unit("Quebra compressão: φ'", "-")
    gamma_comp: float = _unit("Quebra compressão: γ'", "-", gt=0)
    beta_comp: float = _unit("Quebra compressão: β'", "-", gt=0)
    test_roll_diameter_m: float = _unit(
        "Diâmetro dos rolos no ensaio piloto", "m", default=0.8, gt=0
    )
    capacity_factor_fm: float = _unit(
        "Fator de capacidade específica do ensaio (fm)", "-", default=0.015, gt=0
    )
    power_factor_fp: float = _unit("Fator de potência específica (fp)", "kWh/t", default=1.8, gt=0)


class ModsimHpgr(Equipment[ModsimHpgrParams]):
    """HPGR de duas zonas (pré-britagem + compressão de leito) acoplada à pressão (MODSIM HPGR)."""

    type_id = "comminution.hpgr_modsim"
    version = "1"
    name = "Prensa de rolos HPGR (MODSIM)"
    inputs = ("feed",)
    outputs = ("product",)
    Params = ModsimHpgrParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {
            "roll_diameter_m": 1.4,
            "roll_width_m": 1.1,
            "roll_speed_m_s": 1.2,
            "grinding_pressure_mpa": 4.0,
            "critical_nip_angle_deg": 8.0,
            "mu_nip": 1.5,
            "lambda_nip": 3.0,
            "kappa_ref": 12.0,
            "alpha_comp": 0.9,
            "phi": 0.35,
            "gamma": 0.70,
            "beta": 3.0,
            "phi_comp": 0.45,
            "gamma_comp": 0.65,
            "beta_comp": 2.8,
            "test_roll_diameter_m": 0.8,
            "capacity_factor_fm": 0.015,
            "power_factor_fp": 1.8,
        }

    def _geometry_state(self, feed: Stream) -> tuple[float, float, float, float]:
        p = self.params
        rho_f = (feed.solids_density_t_m3 or 3.0) * 1000.0
        q_kg_s = (
            p.roll_speed_m_s * p.roll_diameter_m * p.roll_width_m * rho_f * p.capacity_factor_fm
        )
        alpha_c = float(np.radians(p.critical_nip_angle_deg))
        bulk_rho = rho_f * 0.6
        xc = q_kg_s / (p.roll_width_m * bulk_rho * p.roll_speed_m_s * float(np.cos(alpha_c)))
        xg = max(xc - (1.0 - float(np.cos(alpha_c))) * p.roll_diameter_m, 1e-4)
        kappa_m = (
            ((p.roll_diameter_m / p.test_roll_diameter_m) ** 1.5)
            * p.kappa_ref
            / (p.grinding_pressure_mpa * 1000.0)
        )
        alpha_scaled = p.alpha_comp * p.test_roll_diameter_m / (p.roll_diameter_m * 0.675)
        return q_kg_s * 3.6, xg, kappa_m, alpha_scaled

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        if feed.solids_total_tph <= 0:
            return {"product": feed}
        n = feed.grid.n_classes
        sizes = feed.grid.representative_um * 1e-6
        _, xg, kappa_m, alpha_scaled = self._geometry_state(feed)

        x_up = sizes * (2.0**0.25)
        a_nip = 1.0 / (1.0 + (p.mu_nip * xg / x_up) ** p.lambda_nip)
        a_nip[-1] = 0.0
        a_comp = np.where(x_up > kappa_m, 1.0, (x_up / kappa_m) ** alpha_scaled)
        a_comp[-1] = 0.0
        aa = (1.0 - a_nip) * (1.0 - a_comp)

        # Funções de quebra acumuladas e densidades b_[i, j] (conservando massa em qualquer malha)
        b_den = np.zeros((n, n), dtype=np.float64)
        bp_den = np.zeros((n, n), dtype=np.float64)
        for j in range(n - 1):
            for i in range(j + 1, n):
                r_up = 1.0 if i == j + 1 else sizes[i - 1] / sizes[j]
                r_lo = 0.0 if i == n - 1 else sizes[i] / sizes[j]
                b_up = p.phi * (r_up**p.gamma) + (1.0 - p.phi) * (r_up**p.beta)
                b_lo = p.phi * (r_lo**p.gamma) + (1.0 - p.phi) * (r_lo**p.beta)
                b_den[i, j] = max(b_up - b_lo, 0.0)
                bp_up = p.phi_comp * (r_up**p.gamma_comp) + (1.0 - p.phi_comp) * (r_up**p.beta_comp)
                bp_lo = p.phi_comp * (r_lo**p.gamma_comp) + (1.0 - p.phi_comp) * (r_lo**p.beta_comp)
                bp_den[i, j] = max(bp_up - bp_lo, 0.0)

        # Matriz de cascata PS e transferência D (HPGR.FOR linhas 201-230)
        eff_b = b_den * a_nip[None, :] + bp_den * (a_comp * (1.0 - a_nip))[None, :]
        ps = np.zeros((n, n), dtype=np.float64)
        for i in range(1, n):
            for j in range(i):
                ps[i, j] = eff_b[i, j] + float(np.dot(eff_b[i, j:i], ps[j:i, j]))
        d_mat = ps * aa[:, None]
        np.fill_diagonal(d_mat, aa)

        prod = d_mat @ feed.solids_tph
        return {
            "product": Stream(feed.grid, feed.species, np.clip(prod, 0.0, None), feed.water_tph)
        }

    def indicators(self, inputs: Mapping[str, Stream]) -> dict[str, float]:
        feed, p = inputs["feed"], self.params
        if feed.solids_total_tph <= 0:
            return {}
        cap_tph, xg_m, _, _ = self._geometry_state(feed)
        return {
            "Capacidade (t/h)": cap_tph,
            "Utilização da capacidade (%)": 100.0 * feed.solids_total_tph / cap_tph,
            "Gap operacional Xg (mm)": xg_m * 1000.0,
            "Potência estimada (kW)": p.power_factor_fp * feed.solids_total_tph,
        }
