"""Modelos de peneiramento e classificação de R. P. King / MODSIM (Cap. 4).

Implementa SCRN (peneira ideal), SCR2 (Karra), KSCN (peneira cinética de King),
SCR1 (peneira úmida de Rogers), CYCL (hidrociclone Plitt MODSIM com efeito de
densidade/viscosidade e Rf exato), CYCA (classificador com efeito de densidade)
e ELUT (elutriador hidráulico com velocidade terminal de Concha-Almendra).
"""

from collections.abc import Mapping
from typing import Any, Literal

import numpy as np
from numpy.typing import NDArray

from coreminer.equipment import Equipment, EquipmentParams
from coreminer.equipments.iron_ore import Fraction, _unit
from coreminer.stream import WATER_DENSITY_T_M3, Stream

Vector = NDArray[np.float64]


def terminal_settling_velocity_m_s(
    diameter_m: float,
    solid_density_kg_m3: float,
    fluid_density_kg_m3: float = 1000.0,
    viscosity_pa_s: float = 0.001,
    sphericity: float = 1.0,
) -> float:
    """Velocidade terminal de sedimentação (m/s) por Concha & Almendra (1979).

    Reproduz SETVEL (esférica) e SETVELN (não esférica) do MODSIM (GENLMODS.FOR).
    """
    if diameter_m <= 0 or abs(solid_density_kg_m3 - fluid_density_kg_m3) < 1e-12:
        return 0.0
    ws = 1.333 * abs(solid_density_kg_m3 - fluid_density_kg_m3) * 9.81
    dstar3 = ws * fluid_density_kg_m3 * (diameter_m**3) / (viscosity_pa_s**2)
    scale = (ws * viscosity_pa_s / (fluid_density_kg_m3**2)) ** 0.3333
    if sphericity >= 0.9999:
        dstar = dstar3**0.3333
        ustar = 20.52 * (np.sqrt(1.0 + 0.0921 * np.sqrt(dstar3)) - 1.0) ** 2 / dstar
        v = float(ustar * scale)
    else:
        psi = float(np.clip(sphericity, 0.1, 0.9999))
        fa = (5.42 - 4.75 * psi) / 0.67
        fb = (0.843 * fa * np.log10(psi / 0.065)) ** (-0.5)
        fc = (fluid_density_kg_m3 / solid_density_kg_m3) ** 0.0145
        fd = (solid_density_kg_m3 / fluid_density_kg_m3) ** 0.00725
        alpha = fb * fb
        beta = 1.0 / (np.sqrt(fa) * alpha)
        gamma = fd * fd
        eta = 1.0 / (np.sqrt(fc) * fd * fd)
        dstarm3 = dstar3 * (beta**2) * (eta**2)
        dstarm = dstarm3**0.3333
        vstarm = 20.52 * (np.sqrt(1.0 + 0.0921 * np.sqrt(dstarm3)) - 1.0) ** 2 / dstarm
        vstar = vstarm * alpha * gamma * (beta**0.6667) * (eta**0.6667)
        v = float(vstar * scale)
    return -v if solid_density_kg_m3 < fluid_density_kg_m3 else v


def _fraction_passing_at_size(feed: Stream, size_um: float) -> float:
    """Fração cumulativa passante no tamanho size_um (interpolação log-linear)."""
    total = feed.solids_total_tph
    if total <= 0:
        return 0.0
    apertures = np.array(feed.grid.apertures_um, dtype=np.float64)
    passing = feed.grid.cumulative_passing(feed.solids_by_size_tph)
    if size_um >= apertures[0]:
        return 1.0
    if size_um <= apertures[-1]:
        return float(passing[-1] * (size_um / apertures[-1]))
    # apertures é estritamente decrescente; inverte para np.interp
    log_ap = np.log(apertures[::-1])
    pass_asc = passing[::-1]
    return float(np.clip(np.interp(np.log(size_um), log_ap, pass_asc), 0.0, 1.0))


def _partition_value(x: Vector, clambda: float, model: str) -> Vector:
    """Funções de partição PF1 (Lynch), PF2 (Rosin-Rammler) e PF3 (Logística)."""
    x_pos = np.maximum(x, 1e-12)
    if model == "lynch":
        ws = np.clip(clambda * (x_pos - 1.0), -50.0, 50.0)
        ws1 = np.exp(-min(clambda, 50.0))
        ws2 = np.exp(ws)
        return np.asarray(
            np.clip((ws2 - ws1) / (ws2 - 2.0 * ws1 + 1.0), 0.0, 1.0), dtype=np.float64
        )
    if model == "rosin_rammler":
        ws = np.minimum(0.693 * (x_pos**clambda), 50.0)
        return np.asarray(np.clip(1.0 - np.exp(-ws), 0.0, 1.0), dtype=np.float64)
    # logistic (PF3)
    log_term = np.clip(-clambda * np.log(x_pos), -500.0, 500.0)
    return np.asarray(np.clip(1.0 / (1.0 + np.exp(log_term)), 0.0, 1.0), dtype=np.float64)


# ---------------------------------------------------------------------------
# 1. SCRN — Peneira ideal por eficiência (MODSIM SCRN / MSCRN)
# ---------------------------------------------------------------------------
class IdealScreenParams(EquipmentParams):
    aperture_um: float = _unit("Abertura da malha da peneira", "µm", gt=0)
    efficiency: Fraction = _unit("Eficiência de passagem de finos", "-")
    oversize_moisture_pct: float = _unit(
        "Umidade superficial no oversize", "%", default=0.0, ge=0, lt=100
    )
    units_in_parallel: int = _unit("Número de peneiras em paralelo", "-", default=1, ge=1, le=200)


class IdealScreen(Equipment[IdealScreenParams]):
    """Peneira ideal por eficiência (MODSIM SCRN/MSCRN, King Cap. 4)."""

    type_id = "classification.ideal_screen"
    version = "1"
    name = "Peneira ideal (MODSIM SCRN)"
    inputs = ("feed",)
    outputs = ("oversize", "undersize")
    Params = IdealScreenParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {
            "aperture_um": 500.0,
            "efficiency": 0.90,
            "oversize_moisture_pct": 4.0,
            "units_in_parallel": 1,
        }

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        if feed.solids_total_tph == 0 and feed.water_tph == 0:
            return {"oversize": feed, "undersize": feed}
        n = feed.grid.n_classes
        apertures = feed.grid.apertures_um
        rep = feed.grid.representative_um
        h = p.aperture_um
        factors = np.zeros(n, dtype=np.float64)

        # Classe mais grossa (índice 0)
        if apertures[0] < h:
            factors[0] = 1.0 if rep[0] < h else min(1.0, h / rep[0])
        # Classes intermediárias (1 .. n-2)
        for i in range(1, n - 1):
            d_i = apertures[i]
            d_prev = apertures[i - 1]
            if d_i <= h < d_prev:
                factors[i] = float(np.log(h / d_i) / np.log(d_prev / d_i))
            elif d_prev <= h:
                factors[i] = 1.0
        # Fundo (índice n-1)
        factors[-1] = min(1.0, h / apertures[-1]) if h < apertures[-1] else 1.0

        to_under = np.clip(factors * p.efficiency, 0.0, 1.0)[:, None]
        under_solids = feed.solids_tph * to_under
        over_solids = feed.solids_tph - under_solids

        over_total = float(over_solids.sum())
        wtr_over = (
            min(
                feed.water_tph,
                (p.oversize_moisture_pct / (100.0 - p.oversize_moisture_pct)) * over_total,
            )
            if p.oversize_moisture_pct > 0
            else 0.0
        )
        wtr_under = feed.water_tph - wtr_over
        return {
            "oversize": Stream(feed.grid, feed.species, over_solids, wtr_over),
            "undersize": Stream(feed.grid, feed.species, under_solids, wtr_under),
        }


# ---------------------------------------------------------------------------
# 2. SCR2 — Peneira vibratória de Karra (1978) (MODSIM SCR2 / MSCR2 / KARRA)
# ---------------------------------------------------------------------------
class KarraScreenParams(EquipmentParams):
    aperture_mm: float = _unit("Abertura quadrada da tela (h)", "mm", gt=0)
    wire_diameter_mm: float = _unit("Diâmetro do fio da tela (d_w)", "mm", gt=0)
    inclination_deg: float = _unit("Ângulo de inclinação da peneira (θ)", "°", ge=0, lt=60)
    screen_length_m: float = _unit("Comprimento útil da peneira (L)", "m", gt=0)
    screen_width_m: float = _unit("Largura útil da peneira (W)", "m", gt=0)
    bulk_density_kg_m3: float = _unit("Densidade aparente do minério", "kg/m³", gt=0)
    wet_screening: bool = _unit(
        "Peneiramento úmido (fator E de lavagem de Karra)", "-", default=False
    )
    oversize_moisture_pct: float = _unit(
        "Umidade superficial no oversize", "%", default=0.0, ge=0, lt=100
    )
    units_in_parallel: int = _unit("Número de peneiras em paralelo", "-", default=1, ge=1, le=200)


class KarraScreen(Equipment[KarraScreenParams]):
    """Peneira vibratória de Karra (1978), conforme MODSIM SCR2/KARRA (King Ex. 10.1)."""

    type_id = "classification.karra_screen"
    version = "1"
    name = "Peneira vibratória (Karra / MODSIM SCR2)"
    inputs = ("feed",)
    outputs = ("oversize", "undersize")
    Params = KarraScreenParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {
            "aperture_mm": 0.8,
            "wire_diameter_mm": 0.35,
            "inclination_deg": 18.0,
            "screen_length_m": 4.8,
            "screen_width_m": 2.4,
            "bulk_density_kg_m3": 1800.0,
            "wet_screening": False,
            "oversize_moisture_pct": 5.0,
            "units_in_parallel": 1,
        }

    def _karra_state(self, feed: Stream) -> tuple[float, float, float, float, float]:
        """Retorna (d50_um, ht_mm, w_cap, gc, area_m2) conforme KARRA.FOR e RFSC2."""
        p = self.params
        h_m = p.aperture_mm * 1e-3
        dia_m = p.wire_diameter_mm * 1e-3
        area_m2 = p.screen_length_m * p.screen_width_m
        # Fiel ao KARRA.FOR (linha 10): HT = ((H+DIA)*COS(THETA*0.017)) - DIA
        ht_m = (h_m + dia_m) * float(np.cos(p.inclination_deg * 0.017)) - dia_m
        if ht_m <= 0:
            raise ValueError("Abertura efetiva ht ≤ 0: reduza o ângulo ou o diâmetro do fio")
        ht_um = ht_m * 1e6

        solids_per_unit_tph = feed.solids_total_tph / p.units_in_parallel
        p_ht = _fraction_passing_at_size(feed, ht_um)
        theo = (p_ht * solids_per_unit_tph) / area_m2
        q_pct = (1.0 - p_ht) * 100.0
        r_pct = 100.0 * _fraction_passing_at_size(feed, 0.5 * ht_um)
        xn = _fraction_passing_at_size(feed, 1.25 * ht_um) - _fraction_passing_at_size(
            feed, 0.75 * ht_um
        )
        xn = float(np.clip(xn, 0.0, 0.99))

        oa = 100.0 * (h_m**2) / ((h_m + dia_m) ** 2)
        denom_oaf = max(21.5 * float(np.log10(h_m)) + 101.5, 1.0)
        oaf = oa / denom_oaf

        ht_mm = ht_m * 1000.0
        a_fac = 12.1286 * (ht_mm**0.3162) - 10.2991 if ht_mm < 50.8 else 0.3388 * ht_mm + 14.4122
        a_fac = max(a_fac, 1.83) * oaf
        b_fac = -0.0425 * q_pct + 4.275 if q_pct > 87.0 else -0.012 * q_pct + 1.6
        b_fac = max(b_fac, 0.05)

        if r_pct <= 30.0:
            c_fac = 0.012 * r_pct + 0.7
        elif r_pct < 55.0:
            c_fac = 0.1528 * (r_pct**0.564)
        elif r_pct < 80.0:
            c_fac = 0.0061 * (r_pct**1.37)
        else:
            c_fac = 0.05 * r_pct - 1.5

        d_fac = 1.0  # deck único (S = 1)
        if p.wet_screening:
            t_val = 1.26 * ht_mm
            if t_val < 1.0:
                e_fac = 1.0
            elif t_val <= 2.0:
                e_fac = t_val
            elif t_val < 4.0:
                e_fac = 1.5 + 0.25 * t_val
            elif t_val <= 6.0:
                e_fac = 2.5
            elif t_val <= 10.0:
                e_fac = 3.25 - 0.125 * t_val
            elif t_val < 12.0:
                e_fac = 4.5 - 0.25 * t_val
            elif t_val <= 16.0:
                e_fac = 2.1 - 0.05 * t_val
            elif t_val <= 24.0:
                e_fac = 1.5 - 0.0125 * t_val
            elif t_val <= 32.0:
                e_fac = 1.35 - 0.00625 * t_val
            else:
                e_fac = 1.15
        else:
            e_fac = 1.0

        f_fac = p.bulk_density_kg_m3 / 1602.0
        w_cap = max(a_fac * b_fac * c_fac * d_fac * e_fac * f_fac, 1e-9)
        g_fac = max(0.844 * ((1.0 - xn) ** 3.453), 1e-9)
        gc_fac = max(0.975 * ((1.0 - xn) ** 0.511), 1e-9)
        d50_um = ht_um * (max(theo / (w_cap * g_fac), 1e-12) ** (-0.148))
        return float(d50_um), float(ht_mm), float(w_cap), float(gc_fac), float(area_m2)

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        if feed.solids_total_tph == 0 and feed.water_tph == 0:
            return {"oversize": feed, "undersize": feed}
        if feed.solids_total_tph == 0:
            return {
                "oversize": Stream(feed.grid, feed.species, feed.solids_tph, 0.0),
                "undersize": feed,
            }
        d50_um, _, _, _, _ = self._karra_state(feed)
        to_over = _partition_value(feed.grid.representative_um / d50_um, 5.846, "rosin_rammler")
        over_solids = feed.solids_tph * to_over[:, None]
        under_solids = feed.solids_tph - over_solids

        over_total = float(over_solids.sum())
        wtr_over = (
            min(
                feed.water_tph,
                (p.oversize_moisture_pct / (100.0 - p.oversize_moisture_pct)) * over_total,
            )
            if p.oversize_moisture_pct > 0
            else 0.0
        )
        wtr_under = feed.water_tph - wtr_over
        return {
            "oversize": Stream(feed.grid, feed.species, over_solids, wtr_over),
            "undersize": Stream(feed.grid, feed.species, under_solids, wtr_under),
        }

    def indicators(self, inputs: Mapping[str, Stream]) -> dict[str, float]:
        feed, p = inputs["feed"], self.params
        if feed.solids_total_tph == 0:
            return {}
        d50_um, ht_mm, w_cap, gc_fac, area_m2 = self._karra_state(feed)
        under = self._calculate(inputs)["undersize"]
        tu_per_unit = under.solids_total_tph / p.units_in_parallel
        auf = tu_per_unit / (area_m2 * w_cap * gc_fac)
        return {
            "d50 (µm)": d50_um,
            "Abertura efetiva ht (mm)": ht_mm,
            "Fator de utilização de área": auf,
            "Capacidade corrigida (t/h·m²)": w_cap * gc_fac,
        }

    def warnings(self, inputs: Mapping[str, Stream]) -> list[str]:
        feed = inputs["feed"]
        if feed.solids_total_tph == 0:
            return []
        auf = self.indicators(inputs)["Fator de utilização de área"]
        if auf > 1.0:
            return [
                f"peneira sobrecarregada (fator de utilização {auf:.2f} > 1,0): "
                "aumente a área ou adicione peneiras em paralelo"
            ]
        return []


# ---------------------------------------------------------------------------
# 3. KSCN — Peneira cinética de King (MODSIM KSCN / KineticSreen, King §4.3)
# ---------------------------------------------------------------------------
class KineticScreenParams(EquipmentParams):
    k0_per_s: float = _unit("Constante cinética na região congestionada (k0)", "1/s", gt=0)
    s0_per_s: float = _unit("Constante cinética na região separada (s0)", "1/s", gt=0)
    sigma: float = _unit("Expoente da região separada (σ)", "-", gt=0)
    aperture_mm: float = _unit("Abertura da malha da peneira", "mm", gt=0)
    screen_width_m: float = _unit("Largura da peneira", "m", gt=0)
    screen_length_m: float = _unit("Comprimento da peneira", "m", gt=0)
    transport_velocity_m_s: float = _unit("Velocidade de transporte sobre a tela", "m/s", gt=0)
    adhesion_fraction: Fraction = _unit(
        "Constante de adesão de finos ao oversize", "-", default=0.0
    )
    oversize_moisture_pct: float = _unit(
        "Umidade superficial no oversize", "%", default=0.0, ge=0, lt=100
    )
    units_in_parallel: int = _unit("Número de peneiras em paralelo", "-", default=1, ge=1, le=200)


class KineticScreen(Equipment[KineticScreenParams]):
    """Modelo cinético de peneiramento (regiões congestionada e separada, King §4.3)."""

    type_id = "classification.kinetic_screen"
    version = "1"
    name = "Peneira cinética (King / MODSIM KSCN)"
    inputs = ("feed",)
    outputs = ("oversize", "undersize")
    Params = KineticScreenParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {
            "k0_per_s": 0.4,
            "s0_per_s": 0.6,
            "sigma": 1.8,
            "aperture_mm": 0.5,
            "screen_width_m": 2.0,
            "screen_length_m": 4.0,
            "transport_velocity_m_s": 0.35,
            "adhesion_fraction": 0.0,
            "oversize_moisture_pct": 5.0,
            "units_in_parallel": 1,
        }

    def _simulate_single(self, feed_unit_kg_s: Vector, feed: Stream) -> tuple[Vector, float]:
        p = self.params
        sizes_m = feed.grid.representative_um * 1e-6
        mesh_m = p.aperture_mm * 1e-3
        densities_kg_m3 = np.array(
            [s.density_t_m3 * 1000.0 for s in feed.species], dtype=np.float64
        )

        d80_um = feed.grid.size_at_passing(feed.solids_by_size_tph, 0.8)
        d80_m = (d80_um * 1e-6) if d80_um is not None else float(sizes_m[0])

        out_over = feed_unit_kg_s.copy()
        lc = 0.0
        attach_fr = np.where(sizes_m < mesh_m, p.adhesion_fraction * (1.0 - sizes_m / mesh_m), 0.0)
        n = feed.grid.n_classes

        # Região congestionada (crowded region), passo de 0.02 m como no KineticSreen.for
        while True:
            tms2 = float(out_over.sum())
            if tms2 <= 0:
                break
            spec_vol = float((out_over / densities_kg_m3[None, :]).sum()) / tms2
            bed_depth = tms2 * (spec_vol / 0.6) / (p.screen_width_m * p.transport_velocity_m_s)
            lc = min(lc + 0.02, p.screen_length_m)
            running_tms2 = 0.0
            new_over = np.zeros_like(out_over)
            for i in range(n):
                if sizes_m[i] < mesh_m:
                    koveru = min(
                        p.k0_per_s * (1.0 - sizes_m[i] / mesh_m) / p.transport_velocity_m_s,
                        1.0 / lc,
                    )
                else:
                    koveru = 0.0
                for j in range(out_over.shape[1]):
                    val = feed_unit_kg_s[i, j] * (1.0 - koveru * lc) + attach_fr[i] * running_tms2
                    val = min(max(val, 0.0), float(feed_unit_kg_s[i, j]))
                    new_over[i, j] = val
                    running_tms2 += val
            out_over = new_over
            if bed_depth <= 2.0 * d80_m or lc >= p.screen_length_m:
                break

        # Região separada (separated region)
        rem_len = p.screen_length_m - lc
        if rem_len > 1e-12:
            out_lc = out_over.copy()
            running_tms2 = 0.0
            new_over = np.zeros_like(out_over)
            for i in range(n):
                if sizes_m[i] < mesh_m:
                    soveru = (
                        p.s0_per_s
                        * ((2.0 * (1.0 - sizes_m[i] / mesh_m)) ** p.sigma)
                        / p.transport_velocity_m_s
                    )
                else:
                    soveru = 0.0
                decay = float(np.exp(-min(soveru * rem_len, 500.0)))
                for j in range(out_over.shape[1]):
                    val = out_lc[i, j] * decay + attach_fr[i] * running_tms2
                    val = min(max(val, 0.0), float(feed_unit_kg_s[i, j]))
                    new_over[i, j] = val
                    running_tms2 += val
            out_over = new_over

        return out_over, lc

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        if feed.solids_total_tph == 0 and feed.water_tph == 0:
            return {"oversize": feed, "undersize": feed}
        if feed.solids_total_tph == 0:
            return {
                "oversize": Stream(feed.grid, feed.species, feed.solids_tph, 0.0),
                "undersize": feed,
            }
        feed_unit_kg_s = (feed.solids_tph / p.units_in_parallel) / 3.6
        over_unit_kg_s, _ = self._simulate_single(feed_unit_kg_s, feed)
        over_solids = over_unit_kg_s * 3.6 * p.units_in_parallel
        under_solids = np.clip(feed.solids_tph - over_solids, 0.0, None)
        over_total = float(over_solids.sum())
        wtr_over = (
            min(
                feed.water_tph,
                (p.oversize_moisture_pct / (100.0 - p.oversize_moisture_pct)) * over_total,
            )
            if p.oversize_moisture_pct > 0
            else 0.0
        )
        return {
            "oversize": Stream(feed.grid, feed.species, over_solids, wtr_over),
            "undersize": Stream(feed.grid, feed.species, under_solids, feed.water_tph - wtr_over),
        }

    def indicators(self, inputs: Mapping[str, Stream]) -> dict[str, float]:
        feed, p = inputs["feed"], self.params
        if feed.solids_total_tph == 0:
            return {}
        feed_unit_kg_s = (feed.solids_tph / p.units_in_parallel) / 3.6
        _, lc = self._simulate_single(feed_unit_kg_s, feed)
        return {
            "Comprimento congestionado Lc (m)": lc,
            "Fração congestionada (%)": 100.0 * lc / p.screen_length_m,
        }


# ---------------------------------------------------------------------------
# 4. SCR1 — Peneira úmida / peneira curva de Rogers (1982) (MODSIM SCR1)
# ---------------------------------------------------------------------------
class RogersScreenParams(EquipmentParams):
    d50_um: float = _unit("Tamanho de corte d50 da peneira", "µm", gt=0)
    water_to_undersize: Fraction = _unit("Fração da água para o undersize", "-")
    efficiency_alpha: float = _unit("Parâmetro de nitidez/eficiência de Rogers (α)", "-", gt=0)


class RogersScreen(Equipment[RogersScreenParams]):
    """Peneira úmida / sieve bend de Rogers (1982), conforme MODSIM SCR1 (King Ex. 10.5)."""

    type_id = "classification.rogers_screen"
    version = "1"
    name = "Peneira úmida (Rogers / MODSIM SCR1)"
    inputs = ("feed",)
    outputs = ("oversize", "undersize")
    Params = RogersScreenParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {"d50_um": 600.0, "water_to_undersize": 0.30, "efficiency_alpha": 2.0}

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        if feed.solids_total_tph == 0 and feed.water_tph == 0:
            return {"oversize": feed, "undersize": feed}
        a = 1.0 - p.water_to_undersize  # fração de água ao oversize (bypass de finos)
        ws = feed.grid.representative_um / p.d50_um
        ws1 = p.efficiency_alpha * (1.0 - ws**3)
        # Reproduz SCR1.FOR linhas 94-95 (guarda contra overflow de exp)
        c = np.where(ws1 > 50.0, 0.0, np.where(ws1 < -50.0, 1.0, 1.0 / (1.0 + np.exp(ws1) / ws)))
        s_to_over = np.clip((1.0 - a) * c + a, 0.0, 1.0)[:, None]
        over_solids = feed.solids_tph * s_to_over
        under_solids = feed.solids_tph - over_solids
        wtr_over = a * feed.water_tph
        return {
            "oversize": Stream(feed.grid, feed.species, over_solids, wtr_over),
            "undersize": Stream(feed.grid, feed.species, under_solids, feed.water_tph - wtr_over),
        }


# ---------------------------------------------------------------------------
# 5. CYCL — Hidrociclone Plitt (MODSIM CYCL, King §4.4, Ex. 10.2 e Ex. 10.4)
# ---------------------------------------------------------------------------
class ModsimPlittCycloneParams(EquipmentParams):
    cyclone_m: float = _unit("Diâmetro do ciclone (Dc)", "m", gt=0)
    h_over_dc: float = _unit("Razão altura livre / diâmetro (h/Dc)", "-", gt=0)
    di_over_dc: float = _unit("Razão entrada / diâmetro (Di/Dc)", "-", gt=0, lt=1)
    do_over_dc: float = _unit("Razão vortex finder / diâmetro (Do/Dc)", "-", gt=0, lt=1)
    du_over_dc: float = _unit("Razão ápex / diâmetro (Du/Dc)", "-", gt=0, lt=1)
    head_m: float = _unit("Altura manométrica de polpa na alimentação (H)", "m", gt=0)
    units_in_parallel: int = _unit("Número de ciclones em paralelo", "-", default=1, ge=1, le=500)
    d50_factor: float = _unit("Fator de calibração do corte (F1)", "-", default=1.0, gt=0)
    sharpness_factor: float = _unit("Fator de calibração da nitidez (F2)", "-", default=1.0, gt=0)
    split_factor: float = _unit(
        "Fator de calibração da partição de fluxo (F4)", "-", default=1.0, gt=0
    )
    viscosity_pa_s: float = _unit("Viscosidade efetiva da polpa", "Pa·s", default=0.001, gt=0)
    density_exponent: float = _unit(
        "Expoente de variação de d50 com densidade (n)", "-", default=0.5, ge=0
    )
    slurry_density_fraction: float = _unit(
        "Fração de densidade da polpa na zona de separação", "-", default=0.0, ge=0, lt=1
    )


class ModsimPlittCyclone(Equipment[ModsimPlittCycloneParams]):
    """Hidrociclone Plitt (MODSIM CYCL) com densidade por espécie, viscosidade e Rf exato."""

    type_id = "classification.plitt_modsim"
    version = "1"
    name = "Hidrociclone Plitt (MODSIM CYCL)"
    inputs = ("feed",)
    outputs = ("overflow", "underflow")
    Params = ModsimPlittCycloneParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {
            "cyclone_m": 0.38,
            "h_over_dc": 3.37,
            "di_over_dc": 0.263,
            "do_over_dc": 0.40,
            "du_over_dc": 0.20,
            "head_m": 3.81,
            "units_in_parallel": 1,
            "d50_factor": 1.0,
            "sharpness_factor": 1.0,
            "split_factor": 1.0,
            "viscosity_pa_s": 0.001,
            "density_exponent": 0.5,
            "slurry_density_fraction": 0.037,
        }

    def _compute(self, feed: Stream) -> tuple[Stream, Stream, dict[str, float], bool]:
        p = self.params
        dc = p.cyclone_m
        h = p.h_over_dc * dc
        di = p.di_over_dc * dc
        dov = p.do_over_dc * dc
        du = p.du_over_dc * dc

        tmsf = feed.solids_total_tph / 3.6  # kg/s
        wtr = feed.water_tph / 3.6  # kg/s
        dens = np.array([s.density_t_m3 for s in feed.species], dtype=np.float64)
        solids_by_sp_kg_s = feed.solids_by_species_tph / 3.6
        vs_l_s = float((solids_by_sp_kg_s / dens).sum())  # L/s (equivalente a kg/s / (t/m3))
        sg = tmsf / vs_l_s
        vs = vs_l_s / 1000.0  # m3/s
        q_total = wtr / 1000.0 + vs
        phi = vs / q_total
        q = q_total / p.units_in_parallel

        rho_min = float(dens.min())
        rho_sl = 1.0 + p.slurry_density_fraction * (rho_min - 1.0)
        rel_visc = p.viscosity_pa_s / 0.001

        # Correlação SI exata de CYCL.FOR
        d50_base = (
            p.d50_factor
            * 2690.0
            * (dc**0.46)
            * (di**0.6)
            * (dov**1.21)
            * float(np.exp(6.3 * phi))
            / ((1000.0**0.5) * (du**0.71) * (h**0.38) * (q**0.45))
            * (rel_visc**0.35)
        )
        split_s = (
            p.split_factor
            * 3.79
            * ((du / dov) ** 3.31)
            * (h**0.54)
            * ((du * du + dov * dov) ** 0.36)
            * float(np.exp(0.54 * phi))
            / ((p.head_m**0.24) * (dc**1.11))
        )
        rv = split_s / (split_s + 1.0)
        am = p.sharpness_factor * 2.96 * float(np.exp(-1.58 * rv)) * ((dc * dc * h / q) ** 0.15)

        d_um = feed.grid.representative_um[:, None]
        delta_rho = np.maximum(np.abs(dens - rho_sl), 1e-6)[None, :]
        d50_j = d50_base / (delta_rho**p.density_exponent)
        ws = np.minimum(0.693 * ((d_um / d50_j) ** am), 50.0)
        corr = 1.0 - np.exp(-ws)

        corr_recovery = float((corr * feed.solids_tph).sum()) / feed.solids_total_tph
        denom_rf = max(1.0 - phi * corr_recovery, 1e-9)
        rf = float(np.clip((rv - phi * corr_recovery) / denom_rf, 0.0, 1.0))

        eff = np.clip(corr + rf * (1.0 - corr), 0.0, 1.0)
        under_solids = feed.solids_tph * eff
        over_solids = feed.solids_tph - under_solids
        wtr_under = rf * feed.water_tph
        wtr_over = feed.water_tph - wtr_under

        under = Stream(feed.grid, feed.species, under_solids, wtr_under)
        over = Stream(feed.grid, feed.species, over_solids, wtr_over)

        # Verificação de roping de Mular & Bhappu (1978), CYCL.FOR linhas 138-140
        tms1_kg_s = under.solids_total_tph / 3.6
        wtr1_kg_s = wtr_under / 3.6
        roping = False
        if tms1_kg_s > 0 and (tms1_kg_s + wtr1_kg_s) > 0:
            pu = tms1_kg_s / (tms1_kg_s + wtr1_kg_s)
            du_min = (
                0.145
                - 0.417 / (2.65 - sg + sg / pu)
                + 0.0279 * float(np.log(max(tms1_kg_s / p.units_in_parallel / sg, 1e-9)))
            )
            roping = du < du_min

        d50_avg = float(d50_base / (max(abs(sg - rho_sl), 1e-6) ** p.density_exponent))
        under_cv = (
            100.0
            * (under.solids_total_tph / (under.solids_density_t_m3 or sg))
            / (
                under.solids_total_tph / (under.solids_density_t_m3 or sg)
                + wtr_under / WATER_DENSITY_T_M3
            )
            if (under.solids_total_tph + wtr_under) > 0
            else 0.0
        )
        ind = {
            "d50c médio (µm)": d50_avg,
            "Nitidez m": am,
            "Rv (%)": 100.0 * rv,
            "Água ao underflow Rf (%)": 100.0 * rf,
            "Cv alimentação (%)": 100.0 * phi,
            "Cv no underflow (%)": float(under_cv),
            "Vazão por ciclone (m³/h)": q * 3600.0,
        }
        return over, under, ind, roping

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed = inputs["feed"]
        if feed.solids_total_tph == 0 and feed.water_tph == 0:
            return {"overflow": feed, "underflow": feed}
        if feed.solids_total_tph == 0:
            return {
                "overflow": feed,
                "underflow": Stream(feed.grid, feed.species, feed.solids_tph, 0.0),
            }
        over, under, _, _ = self._compute(feed)
        return {"overflow": over, "underflow": under}

    def indicators(self, inputs: Mapping[str, Stream]) -> dict[str, float]:
        feed = inputs["feed"]
        if feed.solids_total_tph == 0:
            return {}
        _, _, ind, _ = self._compute(feed)
        return ind

    def warnings(self, inputs: Mapping[str, Stream]) -> list[str]:
        feed = inputs["feed"]
        if feed.solids_total_tph == 0:
            return []
        _, _, ind, roping = self._compute(feed)
        found: list[str] = []
        if roping:
            found.append(
                "risco de cordão (roping) pelo critério de Mular-Bhappu: "
                "aumente o ápex (Du/Dc) ou dilua a alimentação"
            )
        if ind["Cv alimentação (%)"] > 40.0:
            found.append(
                f"Cv na alimentação alto ({ind['Cv alimentação (%)']:.1f}% > 40%): "
                "fora da faixa usual da correlação de Plitt"
            )
        return found


# ---------------------------------------------------------------------------
# 6. CYCA — Classificador empírico com efeito de densidade (MODSIM CYCA)
# ---------------------------------------------------------------------------
class DensityClassifierParams(EquipmentParams):
    bypass_fraction: float = _unit("Fração de bypass de finos ao underflow", "-", ge=0, lt=1)
    sharpness_index: float = _unit("Índice de nitidez SI = d25/d75", "-", gt=0, lt=1)
    d50_um: float = _unit("Tamanho de corte d50 para a espécie de referência", "µm", gt=0)
    density_exponent: float = _unit(
        "Expoente de dependência de d50 com a densidade (α)", "-", default=0.5, ge=0
    )
    partition_model: Literal["lynch", "rosin_rammler", "logistic"] = _unit(
        "Curva de partição (lynch, rosin_rammler ou logistic)", "-", default="logistic"
    )
    water_to_underflow: float = _unit(
        "Água ao underflow (0 = usa max(0,05; bypass), padrão MODSIM)",
        "-",
        default=0.0,
        ge=0,
        lt=1,
    )


class DensityClassifier(Equipment[DensityClassifierParams]):
    """Classificador empírico com d50(ρ) por espécie (MODSIM CYCA, King §4.4 / Ex. 10.6)."""

    type_id = "classification.cyclone_density"
    version = "1"
    name = "Classificador por densidade (MODSIM CYCA)"
    inputs = ("feed",)
    outputs = ("overflow", "underflow")
    Params = DensityClassifierParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {
            "bypass_fraction": 0.12,
            "sharpness_index": 0.60,
            "d50_um": 120.0,
            "density_exponent": 0.5,
            "partition_model": "logistic",
            "water_to_underflow": 0.0,
        }

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        if feed.solids_total_tph == 0 and feed.water_tph == 0:
            return {"overflow": feed, "underflow": feed}
        si = p.sharpness_index
        if p.partition_model == "lynch":
            clambda = 1.099 * (1.0 + si) / (1.0 - si)
        elif p.partition_model == "rosin_rammler":
            clambda = -1.5725 / float(np.log(si))
        else:
            clambda = -2.1972 / float(np.log(si))

        dens = np.array([s.density_t_m3 for s in feed.species], dtype=np.float64)
        ref_spgr = dens[0]
        if p.density_exponent == 0.0:
            d50_sp = np.full_like(dens, p.d50_um)
        else:
            d50_sp = (
                p.d50_um
                * (np.maximum(ref_spgr - 1.0, 1e-6) / np.maximum(dens - 1.0, 1e-6))
                ** p.density_exponent
            )

        x = feed.grid.representative_um[:, None] / d50_sp[None, :]
        corr = _partition_value(x, clambda, p.partition_model)
        to_under = np.clip(p.bypass_fraction + (1.0 - p.bypass_fraction) * corr, 0.0, 1.0)
        under_solids = feed.solids_tph * to_under
        over_solids = feed.solids_tph - under_solids

        rw = p.water_to_underflow if p.water_to_underflow > 0.0 else max(0.05, p.bypass_fraction)
        wtr_under = rw * feed.water_tph
        return {
            "overflow": Stream(feed.grid, feed.species, over_solids, feed.water_tph - wtr_under),
            "underflow": Stream(feed.grid, feed.species, under_solids, wtr_under),
        }

    def indicators(self, inputs: Mapping[str, Stream]) -> dict[str, float]:
        feed, p = inputs["feed"], self.params
        if feed.solids_total_tph == 0:
            return {}
        dens = np.array([s.density_t_m3 for s in feed.species], dtype=np.float64)
        ref_spgr = dens[0]
        d50_min = float(
            p.d50_um
            * (np.maximum(ref_spgr - 1.0, 1e-6) / np.maximum(float(dens.max()) - 1.0, 1e-6))
            ** p.density_exponent
        )
        return {
            "d50 espécie ref. (µm)": p.d50_um,
            "d50 espécie mais densa (µm)": d50_min,
        }


# ---------------------------------------------------------------------------
# 7. ELUT — Elutriador hidráulico (MODSIM ELUT + SETVELN)
# ---------------------------------------------------------------------------
class ElutriatorParams(EquipmentParams):
    bypass_fraction: float = _unit("Fração de bypass ao underflow", "-", ge=0, lt=1)
    sharpness_index: float = _unit("Índice de nitidez SI", "-", gt=0, lt=1)
    cut_velocity_m_s: float = _unit("Velocidade ascensional de corte V50", "m/s", gt=0)
    sphericity: float = _unit(
        "Esfericidade média das partículas (ψ)", "-", default=0.8, gt=0.1, le=1.0
    )
    viscosity_pa_s: float = _unit("Viscosidade da água", "Pa·s", default=0.001, gt=0)


class Elutriator(Equipment[ElutriatorParams]):
    """Elutriador hidráulico baseado em velocidade terminal de Concha-Almendra (MODSIM ELUT)."""

    type_id = "classification.elutriator"
    version = "1"
    name = "Elutriador hidráulico (MODSIM ELUT)"
    inputs = ("feed",)
    outputs = ("underflow", "overflow")
    Params = ElutriatorParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {
            "bypass_fraction": 0.10,
            "sharpness_index": 0.65,
            "cut_velocity_m_s": 0.02,
            "sphericity": 0.80,
            "viscosity_pa_s": 0.001,
        }

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        if feed.solids_total_tph == 0 and feed.water_tph == 0:
            return {"underflow": feed, "overflow": feed}
        clambda = -2.1972 / float(np.log(p.sharpness_index))
        n_sizes = feed.grid.n_classes
        n_sp = len(feed.species)
        v_ratio = np.zeros((n_sizes, n_sp), dtype=np.float64)
        sizes_m = feed.grid.representative_um * 1e-6
        for i in range(n_sizes):
            for j, sp in enumerate(feed.species):
                vt = terminal_settling_velocity_m_s(
                    float(sizes_m[i]),
                    sp.density_t_m3 * 1000.0,
                    1000.0,
                    p.viscosity_pa_s,
                    p.sphericity,
                )
                v_ratio[i, j] = max(vt, 0.0) / p.cut_velocity_m_s
        corr = _partition_value(v_ratio, clambda, "logistic")
        to_under = np.clip(p.bypass_fraction + (1.0 - p.bypass_fraction) * corr, 0.0, 1.0)
        under_solids = feed.solids_tph * to_under
        over_solids = feed.solids_tph - under_solids
        wtr_under = p.bypass_fraction * feed.water_tph
        return {
            "underflow": Stream(feed.grid, feed.species, under_solids, wtr_under),
            "overflow": Stream(feed.grid, feed.species, over_solids, feed.water_tph - wtr_under),
        }
