"""Modelos de separação gravítica de R. P. King / MODSIM (Cap. 7).

Implementa DMCY (ciclone de meio denso), DRUM (tambor de meio denso), WOCY
(ciclone somente água), BAUJ (jigue Baum), SHAK (mesa concentradora), SPIR
(espiral concentradora King-Juckes-Stirling), CONE (cone de Reichert por
estratificação) e KNEL (concentrador centrífugo Knelson de Laplante).
"""

from collections.abc import Mapping
from typing import Any, Literal

import numpy as np
from numpy.typing import NDArray
from pydantic import model_validator

from coreminer.equipment import Equipment, EquipmentParams
from coreminer.equipments.iron_ore import _unit
from coreminer.equipments.modsim_classification import terminal_settling_velocity_m_s
from coreminer.stream import Stream

Vector = NDArray[np.float64]


def _parfn1_lynch(x: Vector, corimp: Vector) -> Vector:
    """Curva de partição corrigida de Lynch para pesados (PARFN1 em COALMODS.FOR)."""
    b2 = 1.099 / np.maximum(corimp, 1e-6)
    ws = b2 * (x - 1.0)
    pe = np.exp(np.clip(ws, -50.0, 50.0))
    en = np.where(b2 >= 50.0, 0.0, np.exp(-np.minimum(b2, 50.0)))
    val = (pe - en) / np.maximum(pe + 1.0 - 2.0 * en, 1e-15)
    return np.where(ws >= 14.0, 1.0, np.where(ws <= -14.0, 0.0, np.clip(val, 0.0, 1.0)))


def _lyc_complementary(r: float, ic: float) -> float:
    """Função complementar de Lynch (LYC em GENLMODS.FOR)."""
    b = 1.099 / max(ic, 1e-6)
    arg = b * (r - 1.0)
    if abs(arg) < 18.4:
        we1 = float(np.exp(-b)) if b < 50.0 else 0.0
        we2 = float(np.exp(arg))
        return float(np.clip((1.0 - we1) / (1.0 + we2 - 2.0 * we1), 0.0, 1.0))
    return 1.0 if r < 1.0 - 18.4 / b else 0.0


def _average_size_m(feed: Stream) -> float:
    """Tamanho médio mássico da alimentação em metros (AVSIZE em GENLMODS.FOR)."""
    total = feed.solids_total_tph
    if total <= 0:
        return float(feed.grid.representative_um[0]) * 1e-6
    sizes_m = feed.grid.representative_um * 1e-6
    return float(np.dot(feed.solids_by_size_tph, sizes_m) / total)


def stratify_mixture(
    solids: Vector, densities_t_m3: Vector, hs: float, alpha: float
) -> tuple[Vector, Vector]:
    """Estratificação gravitacional/magnética em leito (BinStratify / N_Stratify, King §7.4).

    Retorna (heavy, light) com a mesma forma de solids e conservação exata de massa.
    """
    total = float(solids.sum())
    hs_c = float(np.clip(hs, 0.0, 1.0))
    if total <= 0 or hs_c <= 0.0:
        return np.zeros_like(solids), solids.copy()
    if hs_c >= 1.0:
        return solids.copy(), np.zeros_like(solids)

    n_sp = solids.shape[1]
    if n_sp == 1 or alpha <= 0.0:
        heavy = solids * hs_c
        return heavy, solids - heavy

    # Caso binário exato (BinStratify em GRAVMODS.FOR)
    if n_sp == 2:
        c1 = float(solids[:, 0].sum()) / (densities_t_m3[0] * 1000.0)
        c2 = float(solids[:, 1].sum()) / (densities_t_m3[1] * 1000.0)
        tot_v = c1 + c2
        if tot_v <= 0:
            return np.zeros_like(solids), solids.copy()
        c1f, c2f = c1 / tot_v, c2 / tot_v
        beta12 = float(alpha * (densities_t_m3[0] - densities_t_m3[1]) * 1000.0)
        if abs(beta12) < 1e-9 or c1f <= 0 or c2f <= 0:
            rec1 = hs_c
            rec2 = hs_c
        elif abs(beta12) > 40.0:
            # Limite de estratificação ideal (evita overflow de exp)
            if beta12 > 0:
                rec1 = min(1.0, hs_c / c1f)
                rec2 = max(0.0, (hs_c - c1f) / c2f)
            else:
                rec2 = min(1.0, hs_c / c2f)
                rec1 = max(0.0, (hs_c - c2f) / c1f)
        else:
            c_ratio = (
                (1.0 - float(np.exp(-beta12 * c1f)))
                * float(np.exp(beta12))
                / (float(np.exp(beta12 * c2f)) - 1.0)
            )
            ws1 = (1.0 + c_ratio * float(np.exp(-beta12 * hs_c))) / (1.0 + c_ratio)
            ws2 = (1.0 + 1.0 / (c_ratio * float(np.exp(-beta12 * hs_c)))) / (1.0 + 1.0 / c_ratio)
            rec1 = float(np.clip(-np.log(ws1) / (beta12 * c1f), 0.0, 1.0))
            rec2 = float(np.clip(np.log(ws2) / (beta12 * c2f), 0.0, 1.0))
        heavy = np.empty_like(solids)
        heavy[:, 0] = rec1 * solids[:, 0]
        heavy[:, 1] = rec2 * solids[:, 1]
        return heavy, solids - heavy

    # Caso multicomponente iterativo (N_Stratify + CRatio em GRAVMODS.FOR)
    vol_by_sp = solids.sum(axis=0) / (densities_t_m3 * 1000.0)
    tv = float(vol_by_sp.sum())
    if tv <= 0:
        return np.zeros_like(solids), solids.copy()
    v_sp = vol_by_sp / tv  # fração volumétrica de cada espécie na alimentação
    rho_i = densities_t_m3 * 1000.0

    # Perfil inicial de Meyer ideal (do mais denso na base v=0 ao mais leve no topo v=1)
    order = np.argsort(rho_i)[::-1]
    v_grid = np.linspace(0.0, 1.0, 101)
    cum_vol = np.cumsum(v_sp[order])
    rho = np.empty(101, dtype=np.float64)
    for k_idx, vv in enumerate(v_grid):
        pos = int(np.searchsorted(cum_vol, vv, side="left"))
        pos = min(pos, n_sp - 1)
        rho[k_idx] = rho_i[order[pos]]

    # Pesos de Simpson para integração em [0, 1] com 100 intervalos
    simp_w = np.ones(101, dtype=np.float64)
    simp_w[1:100:2] = 4.0
    simp_w[2:99:2] = 2.0
    simp_w *= 0.01 / 3.0

    c_prof = np.zeros((101, n_sp), dtype=np.float64)
    for _ in range(25):
        rho_m = rho.copy()
        # Integral cumulativa Tv(v) = int_0^v rho_m(u) du
        tv_grid = np.zeros(101, dtype=np.float64)
        tv_grid[1:] = np.cumsum(0.005 * (rho_m[:-1] + rho_m[1:]))

        raw_c = np.zeros((101, n_sp), dtype=np.float64)
        for j in range(n_sp):
            if v_sp[j] <= 0:
                continue
            dws = -alpha * (rho_i[j] * v_grid - tv_grid)
            shift = float(dws.max())
            exp_val = np.exp(np.clip(dws - shift, -500.0, 0.0))
            gral = float(np.dot(simp_w, exp_val))
            if gral > 0:
                raw_c[:, j] = v_sp[j] * (exp_val / gral)

        ctot = np.maximum(raw_c.sum(axis=1, keepdims=True), 1e-30)
        c_prof = raw_c / ctot
        rho = c_prof @ rho_i
        if float(np.max(np.abs(rho - rho_m))) <= 10.0:
            break

    # Integra concentração de cada espécie até a altura de corte hs
    n_cut = int(np.floor(hs_c * 100.0))
    frac_rem = hs_c * 100.0 - n_cut
    rec_sp = np.zeros(n_sp, dtype=np.float64)
    for j in range(n_sp):
        if v_sp[j] <= 0:
            continue
        area_tot = float(np.dot(simp_w, c_prof[:, j]))
        if area_tot <= 0:
            continue
        # Trapézio em [0, hs]
        area_cut = 0.0
        if n_cut > 0:
            area_cut = float(np.trapezoid(c_prof[: n_cut + 1, j], v_grid[: n_cut + 1]))
        if frac_rem > 0 and n_cut < 100:
            c_end = c_prof[n_cut, j] + frac_rem * (c_prof[n_cut + 1, j] - c_prof[n_cut, j])
            area_cut += 0.5 * (c_prof[n_cut, j] + c_end) * (frac_rem * 0.01)
        rec_sp[j] = float(np.clip(area_cut / area_tot, 0.0, 1.0))

    heavy = solids * rec_sp[None, :]
    return heavy, solids - heavy


# ---------------------------------------------------------------------------
# 1. DMCY — Ciclone de meio denso (MODSIM DMCY, King §7.2 / Ex. 10.5)
# ---------------------------------------------------------------------------
class DenseMediumCycloneParams(EquipmentParams):
    cutpoint_density_t_m3: float = _unit(
        "Densidade operacional do meio ou densidade de corte alvo", "t/m³", gt=1.0
    )
    cyclone_m: float = _unit("Diâmetro do ciclone de meio denso (Dc)", "m", default=0.30, gt=0)
    cutpoint_model: Literal["gottfried_jacobsen", "cutpoint_shift"] = _unit(
        "Modelo de deslocamento do corte (gottfried_jacobsen ou cutpoint_shift)",
        "-",
        default="gottfried_jacobsen",
    )


class DenseMediumCyclone(Equipment[DenseMediumCycloneParams]):
    """Ciclone de meio denso Gottfried-Jacobsen / King-Juckes (MODSIM DMCY, King Ex. 10.5)."""

    type_id = "concentration.dense_medium_cyclone"
    version = "1"
    name = "Ciclone de meio denso (MODSIM DMCY)"
    inputs = ("feed",)
    outputs = ("floats", "sinks")
    Params = DenseMediumCycloneParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {
            "cutpoint_density_t_m3": 3.5,
            "cyclone_m": 0.30,
            "cutpoint_model": "gottfried_jacobsen",
        }

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        if feed.solids_total_tph == 0 and feed.water_tph == 0:
            return {"floats": feed, "sinks": feed}
        if feed.solids_total_tph == 0:
            return {
                "floats": feed,
                "sinks": Stream(feed.grid, feed.species, feed.solids_tph, 0.0),
            }
        sizes_m = feed.grid.representative_um * 1e-6
        av_m = _average_size_m(feed)
        if p.cutpoint_model == "gottfried_jacobsen":
            wncps = 0.98 + 0.1 * np.exp(-1.61 * (sizes_m / av_m)) - 1.0
        else:
            wncps = (
                0.402 * ((sizes_m * 1e6) ** (-0.32))
                if p.cyclone_m <= 0.20
                else np.full_like(sizes_m, 0.081)
            )
        corim = 0.013 + 3.8e-6 / sizes_m if p.cyclone_m <= 0.20 else 0.01 + 18.0e-6 / sizes_m
        cutpt = p.cutpoint_density_t_m3 * (1.0 + wncps)
        dens = np.array([s.density_t_m3 for s in feed.species], dtype=np.float64)
        to_floats = 1.0 - _parfn1_lynch(dens[None, :] / cutpt[:, None], corim[:, None])
        floats_solids = feed.solids_tph * to_floats
        sinks_solids = feed.solids_tph - floats_solids
        wtr_floats = feed.water_tph * (float(floats_solids.sum()) / feed.solids_total_tph)
        return {
            "floats": Stream(feed.grid, feed.species, floats_solids, wtr_floats),
            "sinks": Stream(feed.grid, feed.species, sinks_solids, feed.water_tph - wtr_floats),
        }


# ---------------------------------------------------------------------------
# 2. DRUM — Tambor / vaso de meio denso (MODSIM DRUM, King Ex. 10.5)
# ---------------------------------------------------------------------------
class DenseMediumDrumParams(EquipmentParams):
    cutpoint_density_t_m3: float = _unit("Densidade de corte alvo do tambor", "t/m³", gt=1.0)


class DenseMediumDrum(Equipment[DenseMediumDrumParams]):
    """Tambor de meio denso Gottfried-Jacobsen (MODSIM DRUM, King Cap. 7 / Ex. 10.5)."""

    type_id = "concentration.dense_medium_drum"
    version = "1"
    name = "Tambor de meio denso (MODSIM DRUM)"
    inputs = ("feed",)
    outputs = ("floats", "sinks")
    Params = DenseMediumDrumParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {"cutpoint_density_t_m3": 3.5}

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        if feed.solids_total_tph == 0 and feed.water_tph == 0:
            return {"floats": feed, "sinks": feed}
        if feed.solids_total_tph == 0:
            return {
                "floats": feed,
                "sinks": Stream(feed.grid, feed.species, feed.solids_tph, 0.0),
            }
        sizes_m = feed.grid.representative_um * 1e-6
        av_m = _average_size_m(feed)
        gjr = 0.98 + 0.1 * np.exp(-1.61 * (sizes_m / av_m))
        cutpt = gjr * p.cutpoint_density_t_m3
        corim = 0.015 + 0.25 / (sizes_m * 1000.0)
        dens = np.array([s.density_t_m3 for s in feed.species], dtype=np.float64)
        to_floats = 1.0 - _parfn1_lynch(dens[None, :] / cutpt[:, None], corim[:, None])
        floats_solids = feed.solids_tph * to_floats
        sinks_solids = feed.solids_tph - floats_solids
        # DRUM.FOR linhas 39-41: WTR1 (sinks) = TMS1 * 4/6 (limitado a 0.9*WTR)
        sinks_total = float(sinks_solids.sum())
        wtr_sinks = min(sinks_total * (4.0 / 6.0), 0.9 * feed.water_tph)
        return {
            "floats": Stream(feed.grid, feed.species, floats_solids, feed.water_tph - wtr_sinks),
            "sinks": Stream(feed.grid, feed.species, sinks_solids, wtr_sinks),
        }


# ---------------------------------------------------------------------------
# 3. WOCY — Ciclone somente água (MODSIM WOCY, King Ex. 10.5)
# ---------------------------------------------------------------------------
class WaterOnlyCycloneParams(EquipmentParams):
    cutpoint_model: Literal["gottfried_jacobsen", "hornsby"] = _unit(
        "Modelo de corte (gottfried_jacobsen ou hornsby)", "-", default="gottfried_jacobsen"
    )
    cutpoint_density_t_m3: float = _unit(
        "Densidade de corte alvo (ou d50 em 1 mm no modelo Hornsby)", "t/m³", gt=1.0
    )
    stages: int = _unit("Número de estágios (1 ou 2 em série)", "-", default=2, ge=1, le=2)


class WaterOnlyCyclone(Equipment[WaterOnlyCycloneParams]):
    """Ciclone somente água de 1 ou 2 estágios (MODSIM WOCY, King Ex. 10.5)."""

    type_id = "concentration.water_only_cyclone"
    version = "1"
    name = "Ciclone somente água (MODSIM WOCY)"
    inputs = ("feed",)
    outputs = ("floats", "sinks")
    Params = WaterOnlyCycloneParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {
            "cutpoint_model": "gottfried_jacobsen",
            "cutpoint_density_t_m3": 3.2,
            "stages": 2,
        }

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        if feed.solids_total_tph == 0 and feed.water_tph == 0:
            return {"floats": feed, "sinks": feed}
        if feed.solids_total_tph == 0:
            return {
                "floats": feed,
                "sinks": Stream(feed.grid, feed.species, feed.solids_tph, 0.0),
            }
        sizes_m = feed.grid.representative_um * 1e-6
        av_m = _average_size_m(feed)
        if p.cutpoint_model == "gottfried_jacobsen":
            cutpt = p.cutpoint_density_t_m3 * (0.8 + 0.6 * np.exp(-1.26 * (sizes_m / av_m)))
        else:
            cutpt = 1.0 + (p.cutpoint_density_t_m3 - 1.0) * ((sizes_m / 0.001) ** (-0.5))
        epm = 0.24 * np.maximum(cutpt - 1.0, 1e-4)
        corim = epm / cutpt
        dens = np.array([s.density_t_m3 for s in feed.species], dtype=np.float64)
        pf = 1.0 - _parfn1_lynch(dens[None, :] / cutpt[:, None], corim[:, None])
        if p.stages >= 2:
            pf = pf / np.maximum(1.0 - pf + pf * pf, 1e-12)
        floats_solids = feed.solids_tph * pf
        sinks_solids = feed.solids_tph - floats_solids
        sinks_total = float(sinks_solids.sum())
        wtr_sinks = min(sinks_total * (4.0 / 6.0), 0.9 * feed.water_tph)
        return {
            "floats": Stream(feed.grid, feed.species, floats_solids, feed.water_tph - wtr_sinks),
            "sinks": Stream(feed.grid, feed.species, sinks_solids, wtr_sinks),
        }


# ---------------------------------------------------------------------------
# 4. BAUJ — Jigue Baum (MODSIM BAUJ, King Cap. 7)
# ---------------------------------------------------------------------------
class BaumJigParams(EquipmentParams):
    cutpoint_density_t_m3: float = _unit("Densidade operacional de corte do jigue", "t/m³", gt=1.0)


class BaumJig(Equipment[BaumJigParams]):
    """Jigue Baum com imperfeição dependente da vazão (MODSIM BAUJ, King Cap. 7)."""

    type_id = "concentration.baum_jig"
    version = "1"
    name = "Jigue Baum (MODSIM BAUJ)"
    inputs = ("feed",)
    outputs = ("floats", "sinks")
    Params = BaumJigParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {"cutpoint_density_t_m3": 3.5}

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        if feed.solids_total_tph == 0 and feed.water_tph == 0:
            return {"floats": feed, "sinks": feed}
        if feed.solids_total_tph == 0:
            return {
                "floats": feed,
                "sinks": Stream(feed.grid, feed.species, feed.solids_tph, 0.0),
            }
        tms_kg_s = feed.solids_total_tph / 3.6
        if tms_kg_s <= 88.89:
            corim = 0.044
        elif tms_kg_s <= 93.61:
            corim = 0.134
        elif tms_kg_s <= 119.44:
            corim = 0.087
        else:
            corim = 0.054
        dens = np.array([s.density_t_m3 for s in feed.species], dtype=np.float64)
        to_floats = 1.0 - _parfn1_lynch(
            dens[None, :] / p.cutpoint_density_t_m3, np.full((1, 1), corim)
        )
        floats_solids = feed.solids_tph * to_floats
        sinks_solids = feed.solids_tph - floats_solids
        wtr_floats = feed.water_tph * (float(floats_solids.sum()) / feed.solids_total_tph)
        return {
            "floats": Stream(feed.grid, feed.species, floats_solids, wtr_floats),
            "sinks": Stream(feed.grid, feed.species, sinks_solids, feed.water_tph - wtr_floats),
        }


# ---------------------------------------------------------------------------
# 5. SHAK — Mesa concentradora (MODSIM SHAK, King Cap. 7)
# ---------------------------------------------------------------------------
class ShakingTableParams(EquipmentParams):
    cutpoint_density_t_m3: float = _unit("Densidade de corte alvo da mesa", "t/m³", gt=1.0)
    water_to_tailings_pct: float = _unit(
        "Recuperação de água para o rejeito (leves)", "%", default=70.0, ge=0, le=100
    )


class ShakingTable(Equipment[ShakingTableParams]):
    """Mesa concentradora com corte de Gottfried-Jacobsen (MODSIM SHAK, USBM RI 6239)."""

    type_id = "concentration.shaking_table"
    version = "1"
    name = "Mesa concentradora (MODSIM SHAK)"
    inputs = ("feed",)
    outputs = ("concentrate", "tailings")
    Params = ShakingTableParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {"cutpoint_density_t_m3": 3.5, "water_to_tailings_pct": 70.0}

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        if feed.solids_total_tph == 0 and feed.water_tph == 0:
            return {"concentrate": feed, "tailings": feed}
        if feed.solids_total_tph == 0:
            return {
                "concentrate": Stream(feed.grid, feed.species, feed.solids_tph, 0.0),
                "tailings": feed,
            }
        sizes_m = feed.grid.representative_um * 1e-6
        av_m = _average_size_m(feed)
        gjr = 0.97 + 0.3 * np.exp(-7.7 * (sizes_m / av_m))
        cutpt = gjr * p.cutpoint_density_t_m3
        corim = 0.04 + 0.014 / (sizes_m * 1000.0)
        dens = np.array([s.density_t_m3 for s in feed.species], dtype=np.float64)
        to_conc = _parfn1_lynch(dens[None, :] / cutpt[:, None], corim[:, None])
        conc_solids = feed.solids_tph * to_conc
        tails_solids = feed.solids_tph - conc_solids
        wtr_conc = (1.0 - 0.01 * p.water_to_tailings_pct) * feed.water_tph
        return {
            "concentrate": Stream(feed.grid, feed.species, conc_solids, wtr_conc),
            "tailings": Stream(feed.grid, feed.species, tails_solids, feed.water_tph - wtr_conc),
        }


# ---------------------------------------------------------------------------
# 6. SPIR — Espiral concentradora King-Juckes-Stirling (MODSIM SPIR / MSPIR)
# ---------------------------------------------------------------------------
class ModsimSpiralParams(EquipmentParams):
    inner_splitter: float = _unit(
        "Posição relativa do cortador interno R1 (0 = interno, 1 = externo)", "-", ge=0.0, le=1.0
    )
    outer_splitter: float = _unit(
        "Posição relativa do cortador externo R2 (≥ R1; igual a R1 = sem misto)",
        "-",
        ge=0.0,
        le=1.0,
    )
    units_in_parallel: int = _unit("Número de espirais em paralelo", "-", default=1, ge=1, le=1000)

    @model_validator(mode="after")
    def _splitters_ordered(self) -> "ModsimSpiralParams":
        if self.outer_splitter < self.inner_splitter:
            raise ValueError("Cortador externo R2 deve ser maior ou igual ao interno R1")
        return self


class ModsimSpiral(Equipment[ModsimSpiralParams]):
    """Espiral de 3 produtos King-Juckes-Stirling (1992) (MODSIM SPIR/MSPIR, King §7.3).

    concentrate = produto interno (pesados, OUT1), middlings = misto (OUT3),
    tailings = produto externo (leves, OUT2). Em carvão, o carvão limpo é tailings.
    """

    type_id = "concentration.spiral_modsim"
    version = "1"
    name = "Espiral concentradora 3 produtos (MODSIM SPIR)"
    inputs = ("feed",)
    outputs = ("concentrate", "middlings", "tailings")
    Params = ModsimSpiralParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {"inner_splitter": 0.45, "outer_splitter": 0.70, "units_in_parallel": 40}

    @staticmethod
    def _cutpt(dp_um: float, relsp: float) -> float:
        if dp_um < 880.0:
            log_dp = float(np.log10(max(dp_um, 1.0)))
            inncp = 1.197 * (log_dp**2) - 5.219 * log_dp + 7.248
            coef = 0.45 + 0.0005 * dp_um
            return float(max(inncp * (1.0 - coef * (relsp**5.4)), 1.05))
        coef = 0.5 + 0.000455 * dp_um
        power = 5.4 + 0.0083 * (dp_um - 880.0)
        return float(max(2.26 * (1.0 - coef * (relsp**power)), 1.2))

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        if feed.solids_total_tph == 0 and feed.water_tph == 0:
            return {"concentrate": feed, "middlings": feed, "tailings": feed}

        r1, r2 = p.inner_splitter, p.outer_splitter
        solids_per_unit_tph = feed.solids_total_tph / p.units_in_parallel
        del_cutp = float(np.clip(0.3 * (solids_per_unit_tph - 0.3), 0.0, 0.3))

        def _wrec(r: float) -> float:
            return float(np.clip(1.0 - max(0.972 - 1.026 * (r**7.173), 0.0), 0.0, 1.0))

        wr1 = _wrec(r1)
        wr2 = _wrec(r2) if r2 > r1 else wr1
        wtr1 = feed.water_tph * wr1
        wtr3 = max(0.0, feed.water_tph * wr2 - wtr1) if r2 > r1 else 0.0
        wtr2 = max(0.0, feed.water_tph - wtr1 - wtr3)

        x50 = 0.00186
        n_sizes = feed.grid.n_classes
        out1 = np.zeros_like(feed.solids_tph)
        out3 = np.zeros_like(feed.solids_tph)
        sizes_um = feed.grid.representative_um

        for i in range(n_sizes):
            dp_um = float(sizes_um[i])
            ws = dp_um**0.66
            ic1 = 0.01 + 2.29 / ws + 0.5 * (r1**11)
            cp1 = self._cutpt(dp_um, r1) + del_cutp
            if r2 > r1:
                ic2 = 0.01 + 2.29 / ws + 0.5 * (r2**11)
                cp2 = self._cutpt(dp_um, r2) + del_cutp
            else:
                ic2, cp2 = ic1, cp1

            for j, sp in enumerate(feed.species):
                vt = terminal_settling_velocity_m_s(dp_um * 1e-6, sp.density_t_m3 * 1000.0)
                ps = _lyc_complementary(max(vt, 0.0) / x50, 0.05)
                rec1 = float(
                    np.clip(
                        wr1 * ps
                        + (1.0 - ps) * (1.0 - _lyc_complementary(sp.density_t_m3 / cp1, ic1)),
                        0.0,
                        1.0,
                    )
                )
                out1[i, j] = rec1 * feed.solids_tph[i, j]
                if r2 > r1:
                    rec2 = float(
                        np.clip(
                            wr2 * ps
                            + (1.0 - ps) * (1.0 - _lyc_complementary(sp.density_t_m3 / cp2, ic2)),
                            rec1,
                            1.0,
                        )
                    )
                    out3[i, j] = (rec2 - rec1) * feed.solids_tph[i, j]

        out2 = np.clip(feed.solids_tph - out1 - out3, 0.0, None)
        return {
            "concentrate": Stream(feed.grid, feed.species, out1, wtr1),
            "middlings": Stream(feed.grid, feed.species, out3, wtr3),
            "tailings": Stream(feed.grid, feed.species, out2, wtr2),
        }


# ---------------------------------------------------------------------------
# 7. CONE — Cone de Reichert por estratificação (MODSIM CONE / MCONE)
# ---------------------------------------------------------------------------
class ReichertConeParams(EquipmentParams):
    stratification_alpha: float = _unit(
        "Constante específica de estratificação (α)", "m³/kg", default=0.002, gt=0
    )
    units_in_parallel: int = _unit("Número de cones em paralelo", "-", default=1, ge=1, le=200)
    configuration: Literal[
        "SV", "DSV", "2DSV", "3DSV", "4DSV", "DSVSV", "2DSVSV", "3DSVSV", "2DSVSV.DSV"
    ] = _unit("Configuração da pilha de cones de Reichert", "-", default="4DSV")
    slot_positions: tuple[float, ...] = _unit(
        "Posições dos cortadores (1 a 9) para cada estágio da pilha", "-", min_length=1
    )
    middling_stages: int = _unit(
        "Número de estágios inferiores direcionados ao misto", "-", default=0, ge=0, le=4
    )
    poc_x: float = _unit("Coordenada X do polo de calibração do slot (POC1)", "t/h", default=-31.0)
    poc_y: float = _unit("Coordenada Y do polo de calibração do slot (POC2)", "t/h", default=2.5)
    slot_slope: float = _unit("Inclinação de calibração do slot (SLOPE)", "-", default=0.0359, gt=0)


class ReichertCone(Equipment[ReichertConeParams]):
    """Cone de Reichert por estratificação gravitacional (MODSIM CONE, King §7.4)."""

    type_id = "concentration.reichert_cone"
    version = "1"
    name = "Cone de Reichert (MODSIM CONE)"
    inputs = ("feed",)
    outputs = ("concentrate", "middlings", "tailings")
    Params = ReichertConeParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {
            "stratification_alpha": 0.002,
            "units_in_parallel": 2,
            "configuration": "4DSV",
            "slot_positions": [1.0, 1.0, 1.0, 1.0],
            "middling_stages": 0,
            "poc_x": -31.0,
            "poc_y": 2.5,
            "slot_slope": 0.0359,
        }

    def _sv_cone(
        self, solids: Vector, water_tph: float, dens: Vector, slot: float
    ) -> tuple[Vector, float, Vector, float]:
        """Retorna (tails_solids, tails_water, conc_solids, conc_water)."""
        p = self.params
        tmsf_tph = float(solids.sum())
        if tmsf_tph <= 0:
            zeros = np.zeros_like(solids)
            return zeros, 0.0, zeros, 0.0
        s_term = p.slot_slope * (9.0 - slot)
        fc_tph = (p.poc_y - s_term * p.poc_x) / max(1.0 - s_term, 1e-9)
        if tmsf_tph <= fc_tph:
            return np.zeros_like(solids), 0.0, solids.copy(), water_tph
        tms2_tph = p.poc_y + s_term * (tmsf_tph - p.poc_x)
        hs = float(np.clip(tms2_tph / tmsf_tph, 0.0, 1.0))
        heavy, light = stratify_mixture(solids, dens, hs, p.stratification_alpha)
        tails_tph = float(light.sum())
        w_tails = water_tph * (tails_tph / tmsf_tph)
        return light, w_tails, heavy, water_tph - w_tails

    def _dsv_cone(
        self, solids: Vector, water_tph: float, dens: Vector, slot: float
    ) -> tuple[Vector, float, Vector, float]:
        t1, wt1, c1, wc1 = self._sv_cone(0.5 * solids, 0.5 * water_tph, dens, 5.0)
        t2, wt2, c2, wc2 = self._sv_cone(2.0 * c1, 2.0 * wc1, dens, slot)
        return 2.0 * t1 + t2, 2.0 * wt1 + wt2, c2, wc2

    def _dsvsv_cone(
        self, solids: Vector, water_tph: float, dens: Vector, slot1: float, slot2: float
    ) -> tuple[Vector, float, Vector, float]:
        t1, wt1, c1, wc1 = self._dsv_cone(solids, water_tph, dens, slot1)
        t2, wt2, c2, wc2 = self._sv_cone(c1, wc1, dens, slot2)
        return t1 + t2, wt1 + wt2, c2, wc2

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        if feed.solids_total_tph == 0 and feed.water_tph == 0:
            return {"concentrate": feed, "middlings": feed, "tailings": feed}
        dens = np.array([s.density_t_m3 for s in feed.species], dtype=np.float64)
        n_par = p.units_in_parallel
        cur_s = feed.solids_tph / n_par
        cur_w = feed.water_tph / n_par
        slots = list(p.slot_positions)

        def _slot(idx: int) -> float:
            return slots[idx] if idx < len(slots) else slots[-1]

        conc_s = np.zeros_like(cur_s)
        conc_w = 0.0
        mid_s = np.zeros_like(cur_s)
        mid_w = 0.0

        cfg = p.configuration
        if cfg == "SV":
            cur_s, cur_w, conc_s, conc_w = self._sv_cone(cur_s, cur_w, dens, _slot(0))
        elif cfg == "DSV":
            cur_s, cur_w, conc_s, conc_w = self._dsv_cone(cur_s, cur_w, dens, _slot(0))
        elif cfg == "DSVSV":
            cur_s, cur_w, conc_s, conc_w = self._dsvsv_cone(cur_s, cur_w, dens, _slot(0), _slot(1))
        else:
            stages: list[tuple[str, tuple[float, ...]]]
            if cfg == "2DSV":
                stages = [("DSV", (_slot(0),)), ("DSV", (_slot(1),))]
            elif cfg == "3DSV":
                stages = [("DSV", (_slot(i),)) for i in range(3)]
            elif cfg == "4DSV":
                stages = [("DSV", (_slot(i),)) for i in range(4)]
            elif cfg == "2DSVSV":
                stages = [("DSVSV", (_slot(0), _slot(1))), ("DSVSV", (_slot(2), _slot(3)))]
            elif cfg == "3DSVSV":
                stages = [
                    ("DSVSV", (_slot(0), _slot(1))),
                    ("DSVSV", (_slot(2), _slot(3))),
                    ("DSVSV", (_slot(4), _slot(5))),
                ]
            else:  # 2DSVSV.DSV
                stages = [
                    ("DSVSV", (_slot(0), _slot(1))),
                    ("DSVSV", (_slot(2), _slot(3))),
                    ("DSV", (_slot(4),)),
                ]
            n_stack = len(stages)
            for idx, (kind, st_slots) in enumerate(stages, start=1):
                if kind == "DSV":
                    cur_s, cur_w, c_s, c_w = self._dsv_cone(cur_s, cur_w, dens, st_slots[0])
                else:
                    cur_s, cur_w, c_s, c_w = self._dsvsv_cone(
                        cur_s, cur_w, dens, st_slots[0], st_slots[1]
                    )
                if idx > n_stack - p.middling_stages:
                    mid_s += c_s
                    mid_w += c_w
                else:
                    conc_s += c_s
                    conc_w += c_w

        return {
            "concentrate": Stream(feed.grid, feed.species, conc_s * n_par, conc_w * n_par),
            "middlings": Stream(feed.grid, feed.species, mid_s * n_par, mid_w * n_par),
            "tailings": Stream(feed.grid, feed.species, cur_s * n_par, cur_w * n_par),
        }


# ---------------------------------------------------------------------------
# 8. KNEL — Concentrador centrífugo Knelson (MODSIM KNEL / MKNEL, Laplante)
# ---------------------------------------------------------------------------
class KnelsonConcentratorParams(EquipmentParams):
    max_heavy_recovery_pct: float = _unit(
        "Recuperação máxima da espécie mais densa (ex.: ouro livre)", "%", ge=0, le=100
    )
    fine_middling_recovery_pct: float = _unit(
        "Recuperação de finos da penúltima classe de densidade", "%", default=20.0, ge=0, le=100
    )
    concentrate_kg_per_l_water: float = _unit(
        "Concentração de sólidos no concentrado (kg sólidos / L água)", "kg/L", default=0.5, gt=0
    )
    units_in_parallel: int = _unit("Número de unidades em paralelo", "-", default=1, ge=1, le=200)


class KnelsonConcentrator(Equipment[KnelsonConcentratorParams]):
    """Concentrador centrífugo Knelson segundo Laplante (MODSIM KNEL/MKNEL)."""

    type_id = "concentration.knelson"
    version = "1"
    name = "Concentrador Knelson (MODSIM KNEL)"
    inputs = ("feed",)
    outputs = ("concentrate", "tailings")
    Params = KnelsonConcentratorParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {
            "max_heavy_recovery_pct": 85.0,
            "fine_middling_recovery_pct": 20.0,
            "concentrate_kg_per_l_water": 0.5,
            "units_in_parallel": 1,
        }

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        if feed.solids_total_tph == 0 and feed.water_tph == 0:
            return {"concentrate": feed, "tailings": feed}
        n_sizes = feed.grid.n_classes
        n_sp = len(feed.species)
        sizes_um = feed.grid.representative_um
        # Identifica espécie mais densa (e segunda mais densa se houver)
        order = np.argsort([s.density_t_m3 for s in feed.species])
        heaviest = int(order[-1])
        second_heaviest = int(order[-2]) if n_sp >= 2 else -1

        rec = np.zeros((n_sizes, n_sp), dtype=np.float64)
        log_d = np.log10(np.maximum(sizes_um, 1.0))
        rec_heavy = np.clip(
            0.01 * p.max_heavy_recovery_pct - 1.718 + 1.885 * log_d - 0.517 * (log_d**2),
            0.0,
            1.0,
        )
        rec[:, heaviest] = rec_heavy
        if second_heaviest >= 0:
            rec[:, second_heaviest] = np.clip(
                0.01 * p.fine_middling_recovery_pct * ((sizes_um[-1] / sizes_um) ** 5),
                0.0,
                1.0,
            )

        conc_solids = feed.solids_tph * rec
        tails_solids = feed.solids_tph - conc_solids
        # 1 t/h / (kg/L) = 1 m3/h = 1 t/h de água
        wtr_conc = min(feed.water_tph, float(conc_solids.sum()) / p.concentrate_kg_per_l_water)
        return {
            "concentrate": Stream(feed.grid, feed.species, conc_solids, wtr_conc),
            "tailings": Stream(feed.grid, feed.species, tails_solids, feed.water_tph - wtr_conc),
        }
