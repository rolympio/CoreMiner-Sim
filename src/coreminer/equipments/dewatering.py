"""Modelos de separação sólido-líquido de R. P. King (Cap. 6).

Implementa DWSC (peneira desaguadora K. L. Ng), KYNC (espessador contínuo de
Kynch com curva de fluxo estendida de Wilhelm-Naide e cálculo de sobrecarga) e
FILT (filtro a vácuo/prensa por umidade de torta).
"""

from collections.abc import Mapping
from typing import Any

import numpy as np
from pydantic import model_validator

from coreminer.equipment import Equipment, EquipmentParams
from coreminer.equipments.capacity import CapacityEquipment, CapacityParams
from coreminer.equipments.iron_ore import Fraction, _unit
from coreminer.stream import Stream


def _transvel_m_s(theta_rad: float, omega_rad_s: float, ampl_m: float, xi_rad: float) -> float:
    """Velocidade de transporte em peneira vibratória (TRANSVEL em SCRNMODS.FOR, K. L. Ng 1986)."""
    cost = float(np.cos(theta_rad))
    ay = ampl_m * float(np.sin(xi_rad))
    gy = 9.81 * cost / max((omega_rad_s**2) * ay, 1e-12)
    slope = 1.44 - 2.52 * theta_rad
    xdot = 1.87 * float(np.exp(-slope * gy))
    ax = ampl_m * float(np.cos(xi_rad))
    return max(xdot * omega_rad_s * ax, 1e-6)


# ---------------------------------------------------------------------------
# 1. DWSC — Peneira desaguadora (K. L. Ng 1990, King Ex. 10.5)
# ---------------------------------------------------------------------------
class DewateringScreenParams(CapacityParams):
    ultimate_moisture_pct: float = _unit(
        "Umidade residual limite do material (Wn0)", "%", gt=0, lt=80
    )
    aperture_mm: float = _unit("Abertura da malha da peneira", "mm", gt=0)
    screen_length_m: float = _unit("Comprimento da peneira", "m", gt=0)
    screen_width_m: float = _unit("Largura da peneira", "m", gt=0)
    inclination_deg: float = _unit("Ângulo de inclinação (positivo = aclive)", "°", ge=-30, le=30)
    frequency_rpm: float = _unit("Frequência de vibração", "rpm", gt=0)
    amplitude_mm: float = _unit("Amplitude de vibração", "mm", gt=0)
    vibration_angle_deg: float = _unit("Ângulo de vibração relativo à tela (ξ)", "°", gt=0, lt=90)


class DewateringScreen(CapacityEquipment[DewateringScreenParams]):
    """Peneira desaguadora vibratória de K. L. Ng (1990) (King Cap. 6 / Ex. 10.5)."""

    type_id = "dewatering.dewatering_screen"
    version = "2"
    name = "Peneira desaguadora"
    inputs = ("feed",)
    outputs = ("oversize", "undersize")
    Params = DewateringScreenParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {
            "ultimate_moisture_pct": 8.0,
            "aperture_mm": 0.6,
            "screen_length_m": 3.658,
            "screen_width_m": 0.914,
            "inclination_deg": 5.0,
            "frequency_rpm": 900.0,
            "amplitude_mm": 4.0,
            "vibration_angle_deg": 45.0,
        }

    def _moisture_and_vel(self, feed: Stream) -> tuple[float, float]:
        p = self.params
        theta = float(np.radians(p.inclination_deg))
        omega = 2.0 * np.pi * p.frequency_rpm / 60.0
        ampl_m = p.amplitude_mm * 1e-3
        xi = float(np.radians(p.vibration_angle_deg))
        vel = _transvel_m_s(theta, omega, ampl_m, xi)
        t_res = p.screen_length_m / vel

        wfeed = 100.0 * feed.water_tph / (feed.water_tph + feed.solids_total_tph)
        p_coeff = min(23.4, max(wfeed - p.ultimate_moisture_pct, 0.0))
        mesh_m = p.aperture_mm * 1e-3
        q_exp = 0.33 + 80.9 * (mesh_m - 0.001) if mesh_m > 0.001 else 0.33
        wn = p.ultimate_moisture_pct + p_coeff * (t_res ** (-q_exp))
        return float(np.clip(wn, 0.1, 99.0)), vel

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        if feed.solids_total_tph == 0 and feed.water_tph == 0:
            return {"oversize": feed, "undersize": feed}
        if feed.solids_total_tph == 0:
            return {
                "oversize": Stream(feed.grid, feed.species, feed.solids_tph, 0.0),
                "undersize": feed,
            }
        wn, _ = self._moisture_and_vel(feed)
        wtr_over = min(feed.water_tph, feed.solids_total_tph * wn / (100.0 - wn))
        wtr_under = feed.water_tph - wtr_over

        mesh_um = p.aperture_mm * 1000.0
        water_split_under = (wtr_under / feed.water_tph) if feed.water_tph > 0 else 0.0
        to_under = np.where(feed.grid.representative_um < mesh_um, water_split_under, 0.0)[:, None]
        under_solids = feed.solids_tph * to_under
        over_solids = feed.solids_tph - under_solids

        # Recorrige água do oversize com a massa retida final (DWSC.FOR linhas 240-242)
        over_total = float(over_solids.sum())
        wtr_over = min(feed.water_tph, over_total * wn / (100.0 - wn))
        wtr_under = feed.water_tph - wtr_over
        return {
            "oversize": Stream(feed.grid, feed.species, over_solids, wtr_over),
            "undersize": Stream(feed.grid, feed.species, under_solids, wtr_under),
        }

    def indicators(self, inputs: Mapping[str, Stream]) -> dict[str, float]:
        feed = inputs["feed"]
        width = self.params.screen_width_m
        area = width * self.params.screen_length_m
        values = super().indicators(inputs)
        values.update(
            {
                "Área geométrica da tela (m²)": area,
                "Sólidos por largura (t/h/m)": feed.solids_total_tph / width,
                "Sólidos por área (t/h/m²)": feed.solids_total_tph / area,
                "Polpa por área (m³/h/m²)": feed.pulp_volume_m3h / area,
            }
        )
        if feed.solids_total_tph == 0:
            return values
        wn, vel = self._moisture_and_vel(feed)
        return {
            **values,
            "Umidade prevista no oversize (%)": wn,
            "Velocidade de transporte (m/s)": vel,
        }


# ---------------------------------------------------------------------------
# 2. KYNC — Espessador contínuo de Kynch (King §6.2)
# ---------------------------------------------------------------------------
def _wn_flux(c: float, alphas: list[float], betas: list[float], vt: float) -> float:
    ws1 = 1.0 + sum(a * (c**b) for a, b in zip(alphas, betas, strict=True))
    return float(vt * c / ws1)


def _wn_dflux(c: float, alphas: list[float], betas: list[float], vt: float) -> float:
    ws1 = 1.0
    ws2 = 0.0
    for a, b in zip(alphas, betas, strict=True):
        ac = a * (c**b)
        ws1 += ac
        ws2 += ac * b
    return vt * (1.0 - ws2 / ws1) / ws1


def _wn_d2_d3(c: float, alphas: list[float], betas: list[float], vt: float) -> tuple[float, float]:
    ws1 = 1.0
    ws2 = ws3 = dws1 = dws2 = dws3 = 0.0
    for a, b in zip(alphas, betas, strict=True):
        ac = a * (c**b)
        abc = ac * b
        ws1 += ac
        ws2 += abc / c
        ws3 += abc * (b + 1.0) / c
        dws1 += abc / c
        dws2 += abc * (b - 1.0) / (c * c)
        dws3 += abc * (b + 1.0) * (b - 1.0) / (c * c)
    d2 = -vt * (ws1 * ws3 - 2.0 * c * ws2 * ws2) / (ws1**3)
    d3 = -vt * (dws1 * ws3 + ws1 * dws3 - 2.0 * ws2 * ws2 - 4.0 * c * ws2 * dws2) / (ws1**3)
    return d2, d3


class KynchThickenerParams(EquipmentParams):
    diameter_m: float = _unit("Diâmetro do espessador", "m", gt=0)
    terminal_velocity_m_s: float = _unit(
        "Velocidade terminal de sedimentação de um floco isolado (Vt)", "m/s", gt=0
    )
    alpha_terms: tuple[float, ...] = _unit(
        "Coeficientes α da equação estendida de Wilhelm-Naide (em t/m³)", "-", min_length=1
    )
    beta_terms: tuple[float, ...] = _unit(
        "Expoentes β da equação estendida de Wilhelm-Naide (> 1)", "-", min_length=1
    )

    @model_validator(mode="after")
    def _valid_terms(self) -> "KynchThickenerParams":
        if len(self.alpha_terms) != len(self.beta_terms):
            raise ValueError("alpha_terms e beta_terms devem ter o mesmo comprimento")
        if any(a <= 0 for a in self.alpha_terms):
            raise ValueError("Todos os coeficientes α devem ser positivos")
        if any(b <= 1.0 for b in self.beta_terms):
            raise ValueError("Todos os expoentes β devem ser maiores que 1")
        return self


class KynchThickener(Equipment[KynchThickenerParams]):
    """Espessador ideal de Kynch com curva de fluxo Wilhelm-Naide (King §6.2)."""

    type_id = "dewatering.kynch_thickener"
    version = "1"
    name = "Espessador de Kynch"
    inputs = ("feed",)
    outputs = ("underflow", "overflow")
    Params = KynchThickenerParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {
            "diameter_m": 25.0,
            "terminal_velocity_m_s": 0.0025,
            "alpha_terms": [25.0],
            "beta_terms": [2.2],
        }

    def _solve_kynch(self, feed: Stream) -> tuple[Stream, Stream, dict[str, float], bool]:
        p = self.params
        area = 0.25 * np.pi * (p.diameter_m**2)
        tmsf = feed.solids_total_tph / 3.6  # kg/s
        wtr = feed.water_tph / 3.6  # kg/s
        rho_s = feed.solids_density_t_m3 or 3.0
        spec_vol = 1.0 / (rho_s * 1000.0)  # m3/kg

        psi_f = tmsf / area
        # Converte alphas para kg/m3 (KYNC.FOR linhas 41-43)
        alphas = [a / (1000.0**b) for a, b in zip(p.alpha_terms, p.beta_terms, strict=True)]
        betas = list(p.beta_terms)
        vt = p.terminal_velocity_m_s

        # Ponto de inflexão C_I (onde d²Flux/dC² = 0)
        if len(alphas) == 1:
            ci = float(((1.0 + betas[0]) / (alphas[0] * (betas[0] - 1.0))) ** (1.0 / betas[0]))
            cz = 2.0 * ci
        else:
            k = len(alphas) - 1
            ws = float(np.log(alphas[k] / alphas[k - 1])) / (betas[k - 1] - betas[k])
            cz = max(10.0 * float(np.exp(ws)), 10.0)
            ci = cz
            d2, d3 = _wn_d2_d3(ci, alphas, betas, vt)
            for _ in range(500):
                if d3 >= 0 or ci <= 55.0:
                    break
                ci -= 50.0
                d2, d3 = _wn_d2_d3(ci, alphas, betas, vt)
            for _ in range(500):
                if d2 <= 0 or ci <= 6.0:
                    break
                ci -= 5.0
                d2, d3 = _wn_d2_d3(ci, alphas, betas, vt)
            for _ in range(500):
                if d2 >= 0:
                    break
                ci += 1.0
                d2, d3 = _wn_d2_d3(ci, alphas, betas, vt)
            for _ in range(200):
                d2, d3 = _wn_d2_d3(ci, alphas, betas, vt)
                if abs(d3) < 1e-20:
                    break
                step = -d2 / d3
                ci = max(ci + step, 1e-3)
                if abs(step / ci) < 1e-5:
                    break

        flux_poi = _wn_flux(ci, alphas, betas, vt)
        slope_poi = _wn_dflux(ci, alphas, betas, vt)
        psi_max = flux_poi - ci * slope_poi

        overloaded = psi_f > psi_max
        if overloaded:
            # Sobrecarga: excesso de sólidos vai para o overflow (KYNC.FOR linhas 87-105)
            qu = 0.9 * 0.001 * wtr / area
            tms2 = (psi_f - psi_max) * area
            frac_over = float(np.clip(tms2 / tmsf, 0.0, 1.0))
            over_solids = feed.solids_tph * frac_over
            under_solids = feed.solids_tph - over_solids
            wtr_over_kg_s = float(np.clip(1000.0 * (qu * area - tms2 * spec_vol), 0.0, wtr))
            wtr_under_kg_s = wtr - wtr_over_kg_s
            cd = (tmsf - tms2) / max((tmsf - tms2) * spec_vol + wtr_under_kg_s / 1000.0, 1e-9)
            under = Stream(feed.grid, feed.species, under_solids, wtr_under_kg_s * 3.6)
            over = Stream(feed.grid, feed.species, over_solids, wtr_over_kg_s * 3.6)
        else:
            # Operação normal: resolve concentração conjugada inferior Cm > CI por Newton
            cm = max(ci * 1.5, 0.5 * (ci + cz))
            for _ in range(300):
                f_val = (
                    _wn_flux(cm, alphas, betas, vt) - cm * _wn_dflux(cm, alphas, betas, vt) - psi_f
                )
                d2, _ = _wn_d2_d3(cm, alphas, betas, vt)
                if abs(cm * d2) < 1e-20:
                    break
                # d/dC [Flux - C*dFlux/dC] = -C * d2Flux/dC2
                step = f_val / (cm * d2)
                cc = cm + step
                cm = 0.5 * (cm + ci) if cc <= ci else cc
                if abs(step / max(cm, 1e-9)) < 1e-5:
                    break
            flux_cm = _wn_flux(cm, alphas, betas, vt)
            cd = cm * psi_f / max(psi_f - flux_cm, 1e-12)
            q_under = tmsf / max(cd, 1e-9)
            solid_vol = tmsf * spec_vol
            water_vol = max(q_under - solid_vol, 0.0)
            wtr_under_kg_s = min(water_vol * 1000.0, wtr)
            wtr_over_kg_s = wtr - wtr_under_kg_s
            under = Stream(feed.grid, feed.species, feed.solids_tph.copy(), wtr_under_kg_s * 3.6)
            over = Stream(
                feed.grid, feed.species, np.zeros_like(feed.solids_tph), wtr_over_kg_s * 3.6
            )

        ind = {
            "Área do espessador (m²)": area,
            "Fluxo de sólidos alimentado (kg/m²·s)": psi_f,
            "Fluxo máximo de Kynch (kg/m²·s)": psi_max,
            "Concentração no ponto de inflexão (kg/m³)": ci,
            "Concentração no underflow (kg/m³)": cd,
        }
        return under, over, ind, overloaded

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed = inputs["feed"]
        if feed.solids_total_tph == 0 and feed.water_tph == 0:
            return {"underflow": feed, "overflow": feed}
        if feed.solids_total_tph == 0:
            return {
                "underflow": Stream(feed.grid, feed.species, feed.solids_tph, 0.0),
                "overflow": feed,
            }
        under, over, _, _ = self._solve_kynch(feed)
        return {"underflow": under, "overflow": over}

    def indicators(self, inputs: Mapping[str, Stream]) -> dict[str, float]:
        feed = inputs["feed"]
        if feed.solids_total_tph == 0:
            return {}
        _, _, ind, _ = self._solve_kynch(feed)
        return ind

    def warnings(self, inputs: Mapping[str, Stream]) -> list[str]:
        feed = inputs["feed"]
        if feed.solids_total_tph == 0:
            return []
        _, _, ind, overloaded = self._solve_kynch(feed)
        if overloaded:
            psi_f = ind["Fluxo de sólidos alimentado (kg/m²·s)"]
            psi_max = ind["Fluxo máximo de Kynch (kg/m²·s)"]
            return [
                f"espessador sobrecarregado (fluxo {psi_f:.4f} > "
                f"máximo {psi_max:.4f} kg/m²·s): arraste de sólidos para o overflow"
            ]
        return []


# ---------------------------------------------------------------------------
# 3. FILT — Filtro a vácuo / prensa (King Cap. 6)
# ---------------------------------------------------------------------------
class VacuumFilterParams(EquipmentParams):
    cake_solids_percent: float = _unit(
        "% de sólidos em massa na torta de filtragem", "%", gt=0, le=100
    )
    solids_recovery: Fraction = _unit(
        "Fração de sólidos retidos na torta (1 = filtro ideal)", "-", default=1.0
    )


class VacuumFilter(Equipment[VacuumFilterParams]):
    """Filtro industrial por umidade de torta (King Cap. 6)."""

    type_id = "dewatering.filter"
    version = "1"
    name = "Filtro"
    inputs = ("feed",)
    outputs = ("cake", "filtrate")
    Params = VacuumFilterParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {"cake_solids_percent": 90.0, "solids_recovery": 1.0}

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        if feed.solids_total_tph == 0 and feed.water_tph == 0:
            return {"cake": feed, "filtrate": feed}
        cake_solids = feed.solids_tph * p.solids_recovery
        filt_solids = feed.solids_tph - cake_solids
        cake_total = float(cake_solids.sum())
        frac = p.cake_solids_percent * 0.01
        wtr_cake = cake_total * (1.0 - frac) / frac
        if wtr_cake > feed.water_tph * (1.0 + 1e-9):
            wtr_cake = feed.water_tph
        wtr_filt = max(0.0, feed.water_tph - wtr_cake)
        return {
            "cake": Stream(feed.grid, feed.species, cake_solids, wtr_cake),
            "filtrate": Stream(feed.grid, feed.species, filt_solids, wtr_filt),
        }

    def indicators(self, inputs: Mapping[str, Stream]) -> dict[str, float]:
        feed = inputs["feed"]
        if feed.solids_total_tph == 0:
            return {}
        cake = self._calculate(inputs)["cake"]
        moisture = (
            100.0 * cake.water_tph / (cake.solids_total_tph + cake.water_tph)
            if (cake.solids_total_tph + cake.water_tph) > 0
            else 0.0
        )
        return {"Umidade da torta (%)": moisture}
