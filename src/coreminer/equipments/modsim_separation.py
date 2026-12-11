"""Modelos de separação magnética e flotação de R. P. King / MODSIM (Caps. 8 e 9).

Implementa WDM2 (tambor magnético úmido LIMS com curva Rosin-Rammler por teor
magnético e arraste dependente do tamanho), JNES (separador magnético de alta
intensidade Jones WHIMS por estratificação), KLIM (flotação cinética de Klimpel
com tempo de residência iterativo) e FLTK (flotação cinética de R. P. King com
tamanho de bolha, área superficial e arraste por tamanho).
"""

from collections.abc import Mapping
from typing import Any

import numpy as np
from numpy.typing import NDArray
from pydantic import model_validator

from coreminer.equipment import Equipment, EquipmentParams
from coreminer.equipments.iron_ore import Fraction, _unit
from coreminer.equipments.modsim_gravity import stratify_mixture
from coreminer.stream import Stream

Vector = NDArray[np.float64]


# ---------------------------------------------------------------------------
# 1. WDM2 — Separador magnético de tambor úmido (MODSIM WDM2, King Cap. 8 / Ex. 10.6)
# ---------------------------------------------------------------------------
class WetDrumMagneticParams(EquipmentParams):
    sharpness_index: float = _unit("Índice de nitidez SI da curva Rosin-Rammler", "-", gt=0, lt=1)
    gv50: float = _unit(
        "Teor volumétrico magnético para 50% de recuperação (Gv50)", "-", gt=0, le=1
    )
    bypass_fraction: Fraction = _unit("Fração de bypass de finos ao concentrado magnético", "-")
    bypass_size_coeff: float = _unit(
        "Coeficiente exponencial de redução do bypass com o tamanho", "1/mm", ge=0
    )
    water_to_tailings: Fraction = _unit(
        "Fração de água ao rejeito não-magnético", "-", default=0.80
    )
    magnetic_grade_by_species: tuple[Fraction, ...] = _unit(
        "Fração volumétrica de mineral magnético em cada espécie (na ordem do projeto)",
        "-",
        min_length=1,
    )


class WetDrumMagnetic(Equipment[WetDrumMagneticParams]):
    """Separador magnético de tambor úmido (MODSIM WDM2, King Cap. 8 / Ex. 10.6)."""

    type_id = "concentration.wet_drum_magnetic"
    version = "1"
    name = "Tambor magnético úmido (MODSIM WDM2)"
    inputs = ("feed",)
    outputs = ("concentrate", "tailings")
    Params = WetDrumMagneticParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {
            "sharpness_index": 0.8926,
            "gv50": 0.09,
            "bypass_fraction": 0.466,
            "bypass_size_coeff": 56.0,
            "water_to_tailings": 0.784,
            "magnetic_grade_by_species": [1.0, 0.0],
        }

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        if len(p.magnetic_grade_by_species) != len(feed.species):
            raise ValueError(
                f"Informe {len(feed.species)} teores magnéticos, um por espécie "
                f"({', '.join(s.id for s in feed.species)})"
            )
        if feed.solids_total_tph == 0 and feed.water_tph == 0:
            return {"concentrate": feed, "tailings": feed}
        lam = -1.5725 / float(np.log(p.sharpness_index))
        d_mm = feed.grid.representative_um * 1e-3
        alpha_i = p.bypass_fraction * np.exp(-np.minimum(p.bypass_size_coeff * d_mm, 500.0))
        gv = np.array(p.magnetic_grade_by_species, dtype=np.float64)
        ws = np.minimum(0.69315 * ((gv / p.gv50) ** lam), 50.0)
        rec_mag = 1.0 - np.exp(-ws)
        # WDM2.FOR linhas 38-41: REC = (1 - ALPHA)*REC + ALPHA -> OUT2 (concentrate)
        rec_total = np.clip(
            (1.0 - alpha_i[:, None]) * rec_mag[None, :] + alpha_i[:, None], 0.0, 1.0
        )
        conc_solids = feed.solids_tph * rec_total
        tails_solids = feed.solids_tph - conc_solids
        wtr_tails = p.water_to_tailings * feed.water_tph
        return {
            "concentrate": Stream(feed.grid, feed.species, conc_solids, feed.water_tph - wtr_tails),
            "tailings": Stream(feed.grid, feed.species, tails_solids, wtr_tails),
        }


# ---------------------------------------------------------------------------
# 2. JNES — Separador magnético de alta intensidade Jones WHIMS (MODSIM JNES)
# ---------------------------------------------------------------------------
class JonesWhimsParams(EquipmentParams):
    cut_height_mag: float = _unit(
        "Altura relativa do corte magnético primário (hs1)", "-", gt=0, lt=1
    )
    cut_height_flush: float = _unit(
        "Altura relativa do corte de lavagem para concentrado/misto (hs2)", "-", gt=0, lt=1
    )
    stratification_alpha: float = _unit(
        "Constante de estratificação magnética (função de corrente/placas)", "m³/kg", gt=0
    )
    susceptibility_by_species: tuple[float, ...] = _unit(
        "Susceptibilidade magnética relativa por espécie (maior = mais magnético)",
        "-",
        min_length=1,
    )
    water_to_concentrate: Fraction = _unit(
        "Fração de água direcionada ao concentrado", "-", default=0.0
    )
    water_to_middlings: Fraction = _unit("Fração de água direcionada aos mistos", "-", default=0.0)

    @model_validator(mode="after")
    def _water_valid(self) -> "JonesWhimsParams":
        if self.water_to_concentrate + self.water_to_middlings > 1.0:
            raise ValueError("A soma de água para concentrado e mistos não pode exceder 1")
        return self


class JonesWhims(Equipment[JonesWhimsParams]):
    """Separador magnético úmido de alta intensidade Jones WHIMS (MODSIM JNES, King Cap. 8)."""

    type_id = "concentration.jones_whims"
    version = "1"
    name = "Separador magnético Jones WHIMS (MODSIM JNES)"
    inputs = ("feed",)
    outputs = ("concentrate", "middlings", "tailings")
    Params = JonesWhimsParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {
            "cut_height_mag": 0.65,
            "cut_height_flush": 0.70,
            "stratification_alpha": 0.0025,
            "susceptibility_by_species": [1.0, 0.01],
            "water_to_concentrate": 0.0,
            "water_to_middlings": 0.0,
        }

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        if len(p.susceptibility_by_species) != len(feed.species):
            raise ValueError(
                f"Informe {len(feed.species)} susceptibilidades magnéticas, uma por espécie "
                f"({', '.join(s.id for s in feed.species)})"
            )
        if feed.solids_total_tph == 0 and feed.water_tph == 0:
            return {"concentrate": feed, "middlings": feed, "tailings": feed}
        ms = np.array(p.susceptibility_by_species, dtype=np.float64)
        ms_min, ms_max = float(ms.min()), float(ms.max())
        # JNES.FOR linhas 1094-1100: mapeia susceptibilidade em pseudo-densidade [1, 5]
        if ms_max == ms_min:
            frho = np.full_like(ms, 2.7)
        else:
            frho = 1.0 + 4.0 * (ms - ms_min) / (ms_max - ms_min)

        mag_all, tails_s = stratify_mixture(
            feed.solids_tph, frho, p.cut_height_mag, p.stratification_alpha
        )
        conc_s, mid_s = stratify_mixture(mag_all, frho, p.cut_height_flush, p.stratification_alpha)

        w_conc = p.water_to_concentrate * feed.water_tph
        w_mid = p.water_to_middlings * feed.water_tph
        w_tails = feed.water_tph - w_conc - w_mid
        return {
            "concentrate": Stream(feed.grid, feed.species, conc_s, w_conc),
            "middlings": Stream(feed.grid, feed.species, mid_s, w_mid),
            "tailings": Stream(feed.grid, feed.species, tails_s, w_tails),
        }


# ---------------------------------------------------------------------------
# 3. KLIM — Flotação cinética de Klimpel (MODSIM KLIM / MKLIM / KLIMPEL, King Cap. 9)
# ---------------------------------------------------------------------------
class KlimpelFlotationParams(EquipmentParams):
    cells: int = _unit("Número de células em série no banco", "-", ge=1, le=50)
    cell_volume_m3: float = _unit("Volume total de cada célula", "m³", gt=0)
    gas_holdup_pct: float = _unit("Fração de ar na célula (%)", "%", default=15.0, ge=0, lt=80)
    concentrate_solids_pct: float = _unit(
        "% de sólidos em massa na espuma (concentrado)", "%", default=35.0, gt=1, lt=90
    )
    max_recovery_pct: tuple[float, ...] = _unit(
        "Recuperação máxima assintótica R∞ (%) de cada espécie", "%", min_length=1
    )
    rate_per_min: tuple[float, ...] = _unit(
        "Constante cinética máxima de Klimpel (k) de cada espécie", "1/min", min_length=1
    )
    units_in_parallel: int = _unit("Número de bancos em paralelo", "-", default=1, ge=1, le=50)

    @model_validator(mode="after")
    def _matching_lengths(self) -> "KlimpelFlotationParams":
        if len(self.max_recovery_pct) != len(self.rate_per_min):
            raise ValueError("max_recovery_pct e rate_per_min devem ter o mesmo comprimento")
        if any(not (0 <= r <= 100) for r in self.max_recovery_pct):
            raise ValueError("max_recovery_pct deve estar entre 0 e 100%")
        if any(k < 0 for k in self.rate_per_min):
            raise ValueError("rate_per_min não pode ser negativo")
        return self


class KlimpelFlotation(Equipment[KlimpelFlotationParams]):
    """Banco de flotação célula-a-célula de Klimpel com residência iterativa (MODSIM KLIM)."""

    type_id = "concentration.flotation_klimpel"
    version = "1"
    name = "Flotação cinética de Klimpel (MODSIM KLIM)"
    inputs = ("feed",)
    outputs = ("froth", "tails")
    Params = KlimpelFlotationParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {
            "cells": 4,
            "cell_volume_m3": 10.0,
            "gas_holdup_pct": 15.0,
            "concentrate_solids_pct": 35.0,
            "max_recovery_pct": [15.0, 92.0],
            "rate_per_min": [0.05, 0.80],
            "units_in_parallel": 1,
        }

    def _simulate_bank(self, feed: Stream) -> tuple[Stream, Stream, float]:
        p = self.params
        if len(p.rate_per_min) != len(feed.species):
            raise ValueError(
                f"Informe {len(feed.species)} constantes cinéticas, uma por espécie "
                f"({', '.join(s.id for s in feed.species)})"
            )
        n_par = p.units_in_parallel
        cur_solids_kg_s = (feed.solids_tph / n_par) / 3.6
        cur_wtr_kg_s = (feed.water_tph / n_par) / 3.6
        dens_kg_m3 = np.array([s.density_t_m3 * 1000.0 for s in feed.species], dtype=np.float64)
        pulp_vol = p.cell_volume_m3 * (1.0 - 0.01 * p.gas_holdup_pct)
        r_inf = np.array(p.max_recovery_pct, dtype=np.float64) * 0.01
        kl_s = np.array(p.rate_per_min, dtype=np.float64) / 60.0
        w_ratio = (100.0 - p.concentrate_solids_pct) / p.concentrate_solids_pct

        # Estimativa inicial de theta (MKLIM.FOR linhas 947-966)
        tails_est = cur_solids_kg_s * (1.0 - r_inf[None, :])
        tms2_est = float(cur_solids_kg_s.sum() - tails_est.sum())
        wtr1_est = max(cur_wtr_kg_s - tms2_est * w_ratio, 1e-6)
        tails_vol_est = float((tails_est / dens_kg_m3[None, :]).sum()) + 0.001 * wtr1_est
        theta = pulp_vol / max(tails_vol_est, 1e-6)

        froth_acc = np.zeros_like(cur_solids_kg_s)
        total_theta_s = 0.0

        for _ in range(p.cells):
            cell_feed = cur_solids_kg_s
            cell_wtr = cur_wtr_kg_s
            for _it in range(15):
                kt = kl_s * theta
                ws = r_inf * kt / (1.0 + kt)
                dws_dth = (r_inf * kl_s) / ((1.0 + kt) ** 2)
                factor = 1.0 - ws
                tails_cell = cell_feed * factor[None, :]
                dtails_dth = -cell_feed * dws_dth[None, :]
                tms1 = float(tails_cell.sum())
                tms2 = float(cell_feed.sum()) - tms1
                wtr2 = min(cell_wtr, tms2 * w_ratio)
                wtr1 = max(cell_wtr - wtr2, 0.0)
                dwtr1_dth = float(dtails_dth.sum()) * w_ratio
                t_vol = float((tails_cell / dens_kg_m3[None, :]).sum()) + 0.001 * wtr1
                dtv_dth = float((dtails_dth / dens_kg_m3[None, :]).sum()) + 0.001 * dwtr1_dth
                denom = t_vol + theta * dtv_dth
                if abs(denom) < 1e-12:
                    break
                delta_th = (pulp_vol - theta * t_vol) / denom
                theta = max(theta + delta_th, 1e-3)
                if abs(delta_th) <= 0.01 * theta:
                    break
            kt = kl_s * theta
            rec_cell = np.clip(r_inf * kt / (1.0 + kt), 0.0, 1.0)
            conc_cell = cell_feed * rec_cell[None, :]
            tails_cell = cell_feed - conc_cell
            wtr2_cell = min(cell_wtr, float(conc_cell.sum()) * w_ratio)
            froth_acc += conc_cell
            cur_solids_kg_s = tails_cell
            cur_wtr_kg_s = max(cell_wtr - wtr2_cell, 0.0)
            total_theta_s += theta

        froth_tph = froth_acc * 3.6 * n_par
        tails_tph = np.clip(feed.solids_tph - froth_tph, 0.0, None)
        wtr_tails_tph = min(feed.water_tph, cur_wtr_kg_s * 3.6 * n_par)
        wtr_froth_tph = max(0.0, feed.water_tph - wtr_tails_tph)
        return (
            Stream(feed.grid, feed.species, froth_tph, wtr_froth_tph),
            Stream(feed.grid, feed.species, tails_tph, wtr_tails_tph),
            total_theta_s / 60.0,
        )

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed = inputs["feed"]
        if feed.solids_total_tph == 0 and feed.water_tph == 0:
            return {"froth": feed, "tails": feed}
        froth, tails, _ = self._simulate_bank(feed)
        return {"froth": froth, "tails": tails}

    def indicators(self, inputs: Mapping[str, Stream]) -> dict[str, float]:
        feed = inputs["feed"]
        if feed.solids_total_tph == 0:
            return {}
        _, _, res_min = self._simulate_bank(feed)
        return {
            "Tempo de residência total no banco (min)": res_min,
            "Tempo médio por célula (min)": res_min / self.params.cells,
        }


# ---------------------------------------------------------------------------
# 4. FLTK — Flotação cinética de R. P. King (1972) (MODSIM FLTK / MFLTK)
# ---------------------------------------------------------------------------
class KingFlotationParams(EquipmentParams):
    cells: int = _unit("Número de células em série", "-", ge=1, le=50)
    cell_volume_m3: float = _unit("Volume de cada célula", "m³", gt=0)
    aeration_rate_m3_min_m3: float = _unit(
        "Taxa específica de aeração (m³ ar / min / m³ célula)", "1/min", default=0.8, gt=0
    )
    froth_transmission: Fraction = _unit(
        "Coeficiente de transmissão da espuma (γ)", "-", default=0.5
    )
    bubble_size_mm: float = _unit("Diâmetro médio das bolhas", "mm", default=1.5, gt=0)
    bubble_residence_s: float = _unit(
        "Tempo de residência das bolhas na polpa (τb)", "s", default=4.0, gt=0
    )
    concentrate_solids_pct: float = _unit(
        "% de sólidos em massa na espuma", "%", default=35.0, gt=1, lt=90
    )
    d_max_recovery_um: float = _unit(
        "Tamanho de partícula de recuperação máxima (d_max)", "µm", default=75.0, gt=0
    )
    d_max_floatable_um: float = _unit(
        "Maior tamanho de partícula flotável (ColDel)", "µm", default=500.0, gt=0
    )
    rate_per_s: tuple[float, ...] = _unit(
        "Constante cinética específica de flotação (k) de cada espécie", "m/s", min_length=1
    )
    units_in_parallel: int = _unit("Número de bancos em paralelo", "-", default=1, ge=1, le=50)


class KingFlotation(Equipment[KingFlotationParams]):
    """Modelo cinético distribuído de R. P. King (1972) com carga de bolhas (MODSIM FLTK)."""

    type_id = "concentration.flotation_king"
    version = "1"
    name = "Flotação cinética de King (MODSIM FLTK)"
    inputs = ("feed",)
    outputs = ("froth", "tails")
    Params = KingFlotationParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {
            "cells": 4,
            "cell_volume_m3": 10.0,
            "aeration_rate_m3_min_m3": 0.8,
            "froth_transmission": 0.5,
            "bubble_size_mm": 1.5,
            "bubble_residence_s": 4.0,
            "concentrate_solids_pct": 35.0,
            "d_max_recovery_um": 75.0,
            "d_max_floatable_um": 500.0,
            "rate_per_s": [0.0002, 0.004],
            "units_in_parallel": 1,
        }

    def _simulate_bank(self, feed: Stream) -> tuple[Stream, Stream, float, float]:
        p = self.params
        if len(p.rate_per_s) != len(feed.species):
            raise ValueError(
                f"Informe {len(feed.species)} constantes cinéticas, uma por espécie "
                f"({', '.join(s.id for s in feed.species)})"
            )
        vol = p.cell_volume_m3 * (1.0 - p.aeration_rate_m3_min_m3 * p.bubble_residence_s / 60.0)
        if vol <= 0:
            raise ValueError("Taxa de aeração × tempo de bolha excede o volume da célula")

        n_par = p.units_in_parallel
        gg = p.aeration_rate_m3_min_m3 * p.cell_volume_m3 / 60.0
        bub_m = p.bubble_size_mm * 1e-3
        area_flux = 6.0 * p.bubble_residence_s * gg / (bub_m * vol)
        w_ratio_m3_kg = (100.0 - p.concentrate_solids_pct) / (p.concentrate_solids_pct * 1000.0)

        sizes_m = feed.grid.representative_um * 1e-6
        d_max_m = p.d_max_recovery_um * 1e-6
        col_del_m = p.d_max_floatable_um * 1e-6
        eps = 0.5 * (d_max_m**2)
        phi_d = np.where(
            sizes_m < col_del_m,
            2.33
            * np.sqrt(eps)
            * np.exp(-np.minimum(eps / (sizes_m**2), 500.0))
            / sizes_m
            * (1.0 - (sizes_m / col_del_m) ** 1.5),
            0.0,
        )
        eta_d = 5.55e-4 / sizes_m
        dens_kg_m3 = np.array([s.density_t_m3 * 1000.0 for s in feed.species], dtype=np.float64)
        k_sp = np.array(p.rate_per_s, dtype=np.float64)
        phikk = phi_d[:, None] * k_sp[None, :]

        cur_solids_kg_s = (feed.solids_tph / n_par) / 3.6
        cur_wtr_m3_s = (feed.water_tph / n_par) / 3600.0
        froth_acc = np.zeros_like(cur_solids_kg_s)

        # Estimativa inicial de tempo de residência
        init_vol_flow = float((cur_solids_kg_s / dens_kg_m3[None, :]).sum()) + cur_wtr_m3_s
        theta = vol / max(init_vol_flow, 1e-6)
        sav = 1.0
        total_theta_s = 0.0

        for _ in range(p.cells):
            dsav_dth = 0.0
            for _cyc in range(20):
                nu = theta * p.froth_transmission * phikk * area_flux * sav
                dnu_dth = nu / max(theta, 1e-9) + nu * dsav_dth / max(sav, 1e-9)
                out_t = cur_solids_kg_s / (1.0 + nu)
                conc_c = cur_solids_kg_s - out_t
                dws_dth = -out_t * dnu_dth / (1.0 + nu)
                wk = float((phikk * eta_d[:, None] * out_t).sum())
                dwk_dth = float((phikk * eta_d[:, None] * dws_dth).sum())
                msc = float(conc_c.sum())
                dmst_dth = float(dws_dth.sum())
                vol_st = float((out_t / dens_kg_m3[None, :]).sum())
                dvol_st = float((dws_dth / dens_kg_m3[None, :]).sum())

                ws = theta * wk * p.bubble_residence_s / vol
                if ws < 1e-5:
                    new_sav = 1.0
                    dsav_dth = 0.0
                elif ws < 50.0:
                    exp_w = float(np.exp(-ws))
                    new_sav = (1.0 - exp_w) / ws
                    ws1 = exp_w * (1.0 + ws)
                    dsav_dth = (
                        (ws1 - 1.0) * (1.0 / max(theta, 1e-9) + dwk_dth / max(wk, 1e-12)) / ws
                    )
                else:
                    new_sav = 1.0 / ws
                    dsav_dth = -(1.0 / max(theta, 1e-9) + dwk_dth / max(wk, 1e-12)) / ws

                sav_diff = abs(new_sav - sav)
                sav_prev = sav
                sav = new_sav
                if sav_diff > 0.01 * max(sav_prev, 1e-9):
                    continue

                wt2 = min(cur_wtr_m3_s, w_ratio_m3_kg * msc)
                wt1 = max(cur_wtr_m3_s - wt2, 0.0)
                qpt = wt1 + vol_st
                err = vol - theta * qpt
                dqpt_dth = w_ratio_m3_kg * dmst_dth + dvol_st
                denom = theta * dqpt_dth + qpt
                if abs(denom) > 1e-12:
                    step = err / denom
                    theta = max(theta + step, 0.5 * theta) if (theta + step) <= 0 else theta + step
                if abs(err) <= 0.001 * vol:
                    break

            nu = theta * p.froth_transmission * phikk * area_flux * sav
            out_t = cur_solids_kg_s / (1.0 + nu)
            conc_c = cur_solids_kg_s - out_t
            wt2 = min(cur_wtr_m3_s, w_ratio_m3_kg * float(conc_c.sum()))
            froth_acc += conc_c
            cur_solids_kg_s = out_t
            cur_wtr_m3_s = max(cur_wtr_m3_s - wt2, 0.0)
            total_theta_s += theta

        froth_tph = froth_acc * 3.6 * n_par
        tails_tph = np.clip(feed.solids_tph - froth_tph, 0.0, None)
        wtr_tails_tph = min(feed.water_tph, cur_wtr_m3_s * 3600.0 * n_par)
        wtr_froth_tph = max(0.0, feed.water_tph - wtr_tails_tph)
        return (
            Stream(feed.grid, feed.species, froth_tph, wtr_froth_tph),
            Stream(feed.grid, feed.species, tails_tph, wtr_tails_tph),
            total_theta_s / 60.0,
            100.0 * (1.0 - sav),
        )

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed = inputs["feed"]
        if feed.solids_total_tph == 0 and feed.water_tph == 0:
            return {"froth": feed, "tails": feed}
        froth, tails, _, _ = self._simulate_bank(feed)
        return {"froth": froth, "tails": tails}

    def indicators(self, inputs: Mapping[str, Stream]) -> dict[str, float]:
        feed = inputs["feed"]
        if feed.solids_total_tph == 0:
            return {}
        _, _, res_min, bubble_load_pct = self._simulate_bank(feed)
        return {
            "Tempo de residência total (min)": res_min,
            "Fração de bolhas carregadas (%)": bubble_load_pct,
        }
