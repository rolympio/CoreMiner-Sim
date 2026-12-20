"""Benchmarks de validação contra R. P. King (2001, Cap. 10) e testes dos modelos."""

from typing import Any

import numpy as np
import pytest

from coreminer.equipment import Equipment
from coreminer.equipments.basic import Mixer, MixerParams, SlurryPump, SlurryPumpParams
from coreminer.equipments.classification import (
    DensityClassifier,
    DensityClassifierParams,
    Elutriator,
    ElutriatorParams,
    IdealScreen,
    IdealScreenParams,
    KarraScreen,
    KarraScreenParams,
    KineticScreen,
    KineticScreenParams,
    RogersScreen,
    RogersScreenParams,
    SpeciesPlittCyclone,
    SpeciesPlittCycloneParams,
    terminal_settling_velocity_m_s,
)
from coreminer.equipments.comminution import (
    AustinBallMill,
    AustinBallMillParams,
    CssConeCrusher,
    CssConeCrusherParams,
    GyratoryCrusher,
    GyratoryCrusherParams,
    HerbstFuerstenauMill,
    HerbstFuerstenauMillParams,
    JawCrusher,
    JawCrusherParams,
    RodMill,
    RodMillParams,
    SagMill,
    SagMillParams,
    TwoZoneHpgr,
    TwoZoneHpgrParams,
)
from coreminer.equipments.dewatering import (
    DewateringScreen,
    DewateringScreenParams,
    KynchThickener,
    KynchThickenerParams,
    VacuumFilter,
    VacuumFilterParams,
)
from coreminer.equipments.flotation_magnetic import (
    JonesWhims,
    JonesWhimsParams,
    KingFlotation,
    KingFlotationParams,
    KlimpelFlotation,
    KlimpelFlotationParams,
    WetDrumMagnetic,
    WetDrumMagneticParams,
)
from coreminer.equipments.gravity_models import (
    BaumJig,
    BaumJigParams,
    DenseMediumCyclone,
    DenseMediumCycloneParams,
    DenseMediumDrum,
    DenseMediumDrumParams,
    KnelsonConcentrator,
    KnelsonConcentratorParams,
    ReichertCone,
    ReichertConeParams,
    ShakingTable,
    ShakingTableParams,
    ThreeProductSpiral,
    ThreeProductSpiralParams,
    WaterOnlyCyclone,
    WaterOnlyCycloneParams,
)
from coreminer.sizing import SizeGrid
from coreminer.solver.circuit import Connection, Port, solve_circuit
from coreminer.stream import Species, Stream


def _grid_from_m(sizes_m: list[float]) -> SizeGrid:
    """Constrói SizeGrid cujos representative_um coincidem com o vetor SIZE publicado."""
    s_um = np.array(sizes_m, dtype=np.float64) * 1e6
    apertures = tuple(float(np.sqrt(s_um[i] * s_um[i + 1])) for i in range(len(s_um) - 1))
    return SizeGrid(apertures)


# ---------------------------------------------------------------------------
# Benchmarks do Capítulo 10 de R. P. King (2001)
# ---------------------------------------------------------------------------
def test_king_example_10_1_karra_screen() -> None:
    """Exemplo 10.1 (Fig. 10.3): peneira vibratória Karra (SCR2) em dolomita."""
    sizes = [
        7.6000e-2,
        5.3740e-2,
        3.8000e-2,
        2.6870e-2,
        1.9000e-2,
        1.3435e-2,
        9.5000e-3,
        6.7175e-3,
        4.7500e-3,
        3.3588e-3,
        2.3750e-3,
        1.6794e-3,
    ]
    fracs = [
        1.6016e-2,
        5.2268e-2,
        1.1042e-1,
        1.4117e-1,
        1.4309e-1,
        1.2527e-1,
        9.9413e-2,
        8.3339e-2,
        6.0477e-2,
        4.4507e-2,
        3.2754e-2,
        9.1282e-2,
    ]
    grid = _grid_from_m(sizes)
    feed = Stream(grid, (Species("dolomite", 2.7),), np.array(fracs)[:, None] * (25.063 * 3.6), 0.0)
    unit = KarraScreen(
        KarraScreenParams(
            aperture_mm=31.75,
            wire_diameter_mm=12.7,
            inclination_deg=20.0,
            screen_length_m=4.8768,
            screen_width_m=0.24384,
            bulk_density_kg_m3=1762.2,
            wet_screening=False,
            oversize_moisture_pct=0.0,
            units_in_parallel=1,
        )
    )
    out = unit.calculate({"feed": feed})
    ind = unit.indicators({"feed": feed})
    # Publicado (King Fig. 10.3 / p. 365): 31.3 s ton/h oversize (28.40 t/h),
    # 68.1 s ton/h undersize (61.82 t/h), fator de utilização de área = 1.58.
    over_ston = out["oversize"].solids_total_tph / 0.90718474
    under_ston = out["undersize"].solids_total_tph / 0.90718474
    assert over_ston == pytest.approx(31.3, rel=0.01)
    assert under_ston == pytest.approx(68.1, rel=0.01)
    assert ind["Fator de utilização de área"] == pytest.approx(1.58, rel=0.01)
    assert any("sobrecarregada" in w for w in unit.warnings({"feed": feed}))


def test_king_example_10_2_plitt_cyclone() -> None:
    """Exemplo 10.2 (Fig. 10.7): hidrociclone Plitt (CYCL), Noranda Geco."""
    sizes = [
        5.0000e-3,
        3.5355e-3,
        2.5000e-3,
        1.7678e-3,
        1.2500e-3,
        8.8388e-4,
        6.2500e-4,
        4.4194e-4,
        3.1250e-4,
        2.2097e-4,
        1.5625e-4,
        1.1049e-4,
        7.8125e-5,
        5.5243e-5,
        3.9063e-5,
        2.7621e-5,
        1.9531e-5,
        1.3811e-5,
    ]
    fracs = [
        8.6653e-4,
        3.8013e-3,
        9.4732e-3,
        2.1064e-2,
        3.9047e-2,
        6.0354e-2,
        8.0463e-2,
        1.0325e-1,
        1.2626e-1,
        1.1875e-1,
        1.0190e-1,
        7.9509e-2,
        5.8090e-2,
        4.0406e-2,
        3.2030e-2,
        2.5485e-2,
        2.0278e-2,
        7.8966e-2,
    ]
    grid = _grid_from_m(sizes)
    feed_tph = 116.11 * 3.6
    feed = Stream(
        grid,
        (Species("ore", 3.3),),
        np.array(fracs)[:, None] * feed_tph,
        feed_tph * (100.0 - 66.9) / 66.9,
    )
    unit = SpeciesPlittCyclone(
        SpeciesPlittCycloneParams(
            cyclone_m=0.38,
            h_over_dc=3.3711,
            di_over_dc=0.26316,
            do_over_dc=0.40,
            du_over_dc=0.20,
            head_m=3.81,
            units_in_parallel=3,
            d50_factor=1.0,
            sharpness_factor=0.362,
            split_factor=2.0,
            viscosity_pa_s=0.001,
            density_exponent=0.644,
            slurry_density_fraction=0.037,
        )
    )
    out = unit.calculate({"feed": feed})
    of, uf = out["overflow"], out["underflow"]
    # Publicado (King Fig. 10.7): OF 163.2 t/h (51.4% sol, 154.4 t/h água),
    # UF 254.8 t/h (82.9% sol, 52.4 t/h água).
    assert of.solids_total_tph == pytest.approx(163.2, rel=0.002)
    assert 100.0 * (of.solids_mass_fraction or 0.0) == pytest.approx(51.4, abs=0.1)
    assert of.water_tph == pytest.approx(154.4, rel=0.002)
    assert uf.solids_total_tph == pytest.approx(254.8, rel=0.002)
    assert 100.0 * (uf.solids_mass_fraction or 0.0) == pytest.approx(82.9, abs=0.1)
    assert uf.water_tph == pytest.approx(52.4, rel=0.002)
    # Com 1 ciclone (sobrecarga de sólidos por unidade), dispara alerta de roping de Mular-Bhappu
    tight = SpeciesPlittCyclone(
        SpeciesPlittCycloneParams(**{**unit.params.model_dump(), "units_in_parallel": 1})
    )
    assert any("roping" in w for w in tight.warnings({"feed": feed}))


def test_king_example_10_3_herbst_fuerstenau_mill() -> None:
    """Exemplo 10.3 (Fig. 10.11): moinho de bolas Herbst-Fuerstenau (HFMI)."""
    sizes = [
        5.0000e-3,
        3.5355e-3,
        2.5000e-3,
        1.7678e-3,
        1.2500e-3,
        8.8388e-4,
        6.2500e-4,
        4.4194e-4,
        3.1250e-4,
        2.2097e-4,
        1.5625e-4,
        1.1049e-4,
        7.8125e-5,
        5.5243e-5,
        3.9063e-5,
        2.7621e-5,
        1.9531e-5,
        1.3811e-5,
    ]
    fracs = [
        1.8430e-3,
        5.6416e-3,
        1.4131e-2,
        3.1911e-2,
        5.2851e-2,
        7.7694e-2,
        1.0016e-1,
        1.2554e-1,
        1.4435e-1,
        1.2569e-1,
        9.7940e-2,
        6.5088e-2,
        4.1503e-2,
        2.7115e-2,
        2.0721e-2,
        1.5872e-2,
        1.2158e-2,
        3.9797e-2,
    ]
    grid = _grid_from_m(sizes)
    feed_tph = 71.58 * 3.6
    feed = Stream(
        grid,
        (Species("ore", 3.3),),
        np.array(fracs)[:, None] * feed_tph,
        feed_tph * (100.0 - 77.5) / 77.5,
    )
    mill = HerbstFuerstenauMill(
        HerbstFuerstenauMillParams(
            se1=0.60,
            zeta1=0.80,
            zeta2=-0.312,
            beta=3.70,
            gamma=0.748,
            delta=0.0,
            phi5=0.72,
            power_kw=616.0,
        )
    )
    prod = mill.calculate({"feed": feed})["product"]
    ind = mill.indicators({"feed": feed})
    assert ind["Energia específica (kWh/t)"] == pytest.approx(616.0 / feed.solids_total_tph)
    pass_75 = float(
        np.interp(
            np.log(75.0),
            np.log(np.array(grid.apertures_um)[::-1]),
            grid.cumulative_passing(prod.solids_by_size_tph)[::-1],
        )
    )
    pass_150 = float(
        np.interp(
            np.log(150.0),
            np.log(np.array(grid.apertures_um)[::-1]),
            grid.cumulative_passing(prod.solids_by_size_tph)[::-1],
        )
    )
    # Dados medidos do Ex10-3BallMill.siz: 21.1% < 75 µm e 37.8% < 150 µm
    assert 100.0 * pass_75 == pytest.approx(21.1, abs=0.5)
    assert 100.0 * pass_150 == pytest.approx(37.8, abs=1.0)
    # Mais potência produz produto mais fino
    higher = HerbstFuerstenauMill(
        HerbstFuerstenauMillParams(**{**mill.params.model_dump(), "power_kw": 900.0})
    )
    assert higher.indicators({"feed": feed})["P80 (µm)"] < ind["P80 (µm)"]


def test_king_example_10_4_rod_ball_cyclone_closed_circuit() -> None:
    """Exemplo 10.4 (Fig. 10.14): circuito fechado RODM + HFMI + CYCL."""
    sizes = [
        2.0000e-2,
        1.4142e-2,
        1.0000e-2,
        7.0711e-3,
        5.0000e-3,
        3.5355e-3,
        2.5000e-3,
        1.7678e-3,
        1.2500e-3,
        8.8388e-4,
        6.2500e-4,
        4.4194e-4,
        3.1250e-4,
        2.2097e-4,
        1.5625e-4,
        1.1049e-4,
        7.8125e-5,
        5.5243e-5,
        3.9063e-5,
        2.7621e-5,
    ]
    fracs = [
        9.4771e-2,
        9.8815e-2,
        1.2718e-1,
        7.2154e-2,
        5.7794e-2,
        4.5299e-2,
        4.4122e-2,
        5.8178e-2,
        3.9838e-2,
        3.4891e-2,
        3.5182e-2,
        3.3148e-2,
        3.4311e-2,
        3.2503e-2,
        3.1458e-2,
        2.7842e-2,
        2.3568e-2,
        1.8617e-2,
        1.5417e-2,
        7.4918e-2,
    ]
    grid = _grid_from_m(sizes)
    sp = (Species("ore", 3.3),)
    feed_tph = 44.53 * 3.6
    feed = Stream(grid, sp, np.array(fracs)[:, None] * feed_tph, feed_tph * (100.0 - 76.1) / 76.1)
    units: dict[str, Equipment[Any]] = {
        "rod_mill": RodMill(
            RodMillParams(
                alpha=0.589,
                beta=3.696,
                gamma=1.481,
                delta=0.0,
                a_per_min=1.233,
                phi5=0.242,
                residence_min=4.46,
                mu_mm=1.398,
                lambda_sel=0.736,
                velocity_coeff=0.11,
            )
        ),
        "sump": Mixer(MixerParams(n_inputs=3)),
        "cyclone": SpeciesPlittCyclone(
            SpeciesPlittCycloneParams(
                cyclone_m=0.38,
                h_over_dc=3.3711,
                di_over_dc=0.26316,
                do_over_dc=0.40,
                du_over_dc=0.20,
                head_m=3.81,
                units_in_parallel=3,
                d50_factor=1.0,
                sharpness_factor=0.20,
                split_factor=1.0,
                viscosity_pa_s=0.001,
                density_exponent=0.64,
                slurry_density_fraction=0.037,
            )
        ),
        "ball_mill": HerbstFuerstenauMill(
            HerbstFuerstenauMillParams(
                se1=0.80,
                zeta1=0.80,
                zeta2=-0.312,
                beta=3.70,
                gamma=0.748,
                delta=0.0,
                phi5=0.72,
                power_kw=616.0,
            )
        ),
    }
    conns = (
        Connection(Port("rod_mill", "product"), Port("sump", "first")),
        Connection(Port("ball_mill", "product"), Port("sump", "second")),
        Connection(Port("sump", "product"), Port("cyclone", "feed")),
        Connection(Port("cyclone", "underflow"), Port("ball_mill", "feed")),
    )
    # Água de diluição na caixa de bomba (295.24 t/h -> 54.9% sólidos na alimentação do ciclone)
    makeup = Stream(grid, sp, np.zeros((grid.n_classes, 1)), 295.24)
    res = solve_circuit(
        units, conns, {Port("rod_mill", "feed"): feed, Port("sump", "input_3"): makeup}
    )
    of = res.streams[Port("cyclone", "overflow")]
    uf = res.streams[Port("cyclone", "underflow")]
    # Fig. 10.14: OF 160.1 t/h (31.7% sol), UF 294.5 t/h, BM 294.3 t/h
    assert of.solids_total_tph == pytest.approx(feed_tph, rel=1e-4)
    assert 100.0 * (of.solids_mass_fraction or 0.0) == pytest.approx(31.7, abs=0.1)
    assert uf.solids_total_tph == pytest.approx(294.5, rel=0.005)


def test_king_example_10_5_coal_washing_plant() -> None:
    """Exemplo 10.5 (Fig. 10.16 / Tabela 10.5): usina de carvão com 6 modelos."""
    sizes = [
        7.5000e-2,
        5.3033e-2,
        3.7500e-2,
        2.6517e-2,
        1.8750e-2,
        1.3258e-2,
        9.3750e-3,
        6.6291e-3,
        4.6875e-3,
        3.3146e-3,
        2.3438e-3,
        1.6573e-3,
        1.1719e-3,
        8.2864e-4,
        5.8594e-4,
        4.1432e-4,
        2.9297e-4,
        2.0716e-4,
        1.4648e-4,
        1.0358e-4,
        7.3242e-5,
        5.1790e-5,
        3.6621e-5,
        2.5895e-5,
        1.8311e-5,
    ]
    size_fracs = [
        4.8416e-2,
        6.5454e-2,
        9.6470e-2,
        1.1637e-1,
        1.0737e-1,
        9.1284e-2,
        7.4877e-2,
        6.0417e-2,
        5.3512e-2,
        4.6631e-2,
        4.0101e-2,
        3.4117e-2,
        2.8773e-2,
        2.4095e-2,
        1.7101e-2,
        1.2642e-2,
        1.1027e-2,
        9.6007e-3,
        9.1745e-3,
        8.3741e-3,
        7.0471e-3,
        5.9155e-3,
        4.9736e-3,
        4.1816e-3,
        2.2080e-2,
    ]
    dens = [1.303, 1.325, 1.375, 1.425, 1.475, 1.550, 1.650, 1.750, 1.985, 2.534]
    ash = np.array([0.0296, 0.0593, 0.1104, 0.1607, 0.2278, 0.2899, 0.3643, 0.4571, 0.5899, 0.8152])
    # Distribuição de lavabilidade por faixa de tamanho (Ex10-5CoalWashingPlant.sid)
    w_bands = [
        ([0.377, 0.311, 0.019, 0.014, 0.024, 0.040, 0.037, 0.029, 0.090, 0.059], 2),
        ([0.424, 0.280, 0.074, 0.029, 0.020, 0.054, 0.034, 0.019, 0.040, 0.026], 2),
        ([0.410, 0.301, 0.090, 0.044, 0.019, 0.036, 0.024, 0.018, 0.033, 0.025], 2),
        ([0.503, 0.234, 0.081, 0.043, 0.017, 0.024, 0.017, 0.014, 0.028, 0.039], 8),
        ([0.630, 0.142, 0.059, 0.032, 0.014, 0.022, 0.013, 0.009, 0.024, 0.055], 4),
        ([0.607, 0.129, 0.040, 0.049, 0.021, 0.029, 0.017, 0.010, 0.027, 0.071], 2),
        ([0.4894, 0.104, 0.0322, 0.0395, 0.0169, 0.0234, 0.0137, 0.0081, 0.0218, 0.251], 5),
    ]
    g_rows = [row for row, rep in w_bands for _ in range(rep)]
    solids_mat = (np.array(size_fracs)[:, None] * np.array(g_rows)) * (27.78 * 3.6)

    grid = _grid_from_m(sizes)
    species = tuple(Species(f"sg_{j + 1}", dens[j]) for j in range(10))
    feed = Stream(grid, species, solids_mat, 0.0)

    scrn = IdealScreen(
        IdealScreenParams(aperture_um=9500.0, efficiency=0.90, oversize_moisture_pct=4.0)
    )
    scr1 = RogersScreen(
        RogersScreenParams(d50_um=600.0, water_to_undersize=0.30, efficiency_alpha=2.0)
    )
    dwsc = DewateringScreen(
        DewateringScreenParams(
            ultimate_moisture_pct=7.35,
            aperture_mm=0.6,
            screen_length_m=3.658,
            screen_width_m=0.914,
            inclination_deg=15.0,
            frequency_rpm=300.0,
            amplitude_mm=20.0,
            vibration_angle_deg=45.0,
        )
    )
    dmcy = DenseMediumCyclone(
        DenseMediumCycloneParams(
            cutpoint_density_t_m3=1.41, cyclone_m=0.30, cutpoint_model="gottfried_jacobsen"
        )
    )
    drum = DenseMediumDrum(DenseMediumDrumParams(cutpoint_density_t_m3=1.44))
    wocy = WaterOnlyCyclone(
        WaterOnlyCycloneParams(
            cutpoint_model="gottfried_jacobsen", cutpoint_density_t_m3=1.56, stages=2
        )
    )

    s1_in = Stream(grid, species, feed.solids_tph, 7.2)
    scrn_out = scrn.calculate({"feed": s1_in})
    w_scr1 = max(
        0.0, scrn_out["undersize"].solids_total_tph * 70.0 / 30.0 - scrn_out["undersize"].water_tph
    )
    w_drum = max(
        0.0, scrn_out["oversize"].solids_total_tph * 70.0 / 30.0 - scrn_out["oversize"].water_tph
    )
    scr1_out = scr1.calculate(
        {
            "feed": Stream(
                grid,
                species,
                scrn_out["undersize"].solids_tph,
                scrn_out["undersize"].water_tph + w_scr1,
            )
        }
    )
    dwsc_out = dwsc.calculate({"feed": scr1_out["oversize"]})
    w_dmcy = max(
        0.0, dwsc_out["oversize"].solids_total_tph * 70.0 / 30.0 - dwsc_out["oversize"].water_tph
    )

    zeros = np.zeros((grid.n_classes, len(species)))
    units: dict[str, Equipment[Any]] = {
        "m_feed": Mixer(MixerParams(n_inputs=2)),
        "scrn": scrn,
        "m_scr1": Mixer(MixerParams(n_inputs=2)),
        "scr1": scr1,
        "dwsc": dwsc,
        "m_dmcy": Mixer(MixerParams(n_inputs=2)),
        "dmcy": dmcy,
        "m_drum": Mixer(MixerParams(n_inputs=2)),
        "drum": drum,
        "m_wocy": Mixer(MixerParams(n_inputs=2)),
        "wocy": wocy,
        "clean": Mixer(MixerParams(n_inputs=3)),
        "discard": Mixer(MixerParams(n_inputs=3)),
    }
    conns = (
        Connection(Port("m_feed", "product"), Port("scrn", "feed")),
        Connection(Port("scrn", "undersize"), Port("m_scr1", "first")),
        Connection(Port("m_scr1", "product"), Port("scr1", "feed")),
        Connection(Port("scr1", "oversize"), Port("dwsc", "feed")),
        Connection(Port("dwsc", "oversize"), Port("m_dmcy", "first")),
        Connection(Port("m_dmcy", "product"), Port("dmcy", "feed")),
        Connection(Port("scrn", "oversize"), Port("m_drum", "first")),
        Connection(Port("m_drum", "product"), Port("drum", "feed")),
        Connection(Port("scr1", "undersize"), Port("m_wocy", "first")),
        Connection(Port("dwsc", "undersize"), Port("m_wocy", "second")),
        Connection(Port("m_wocy", "product"), Port("wocy", "feed")),
        Connection(Port("drum", "floats"), Port("clean", "first")),
        Connection(Port("dmcy", "floats"), Port("clean", "second")),
        Connection(Port("wocy", "floats"), Port("clean", "input_3")),
        Connection(Port("drum", "sinks"), Port("discard", "first")),
        Connection(Port("dmcy", "sinks"), Port("discard", "second")),
        Connection(Port("wocy", "sinks"), Port("discard", "input_3")),
    )
    res = solve_circuit(
        units,
        conns,
        {
            Port("m_feed", "first"): feed,
            Port("m_feed", "second"): Stream(grid, species, zeros, 7.2),
            Port("m_scr1", "second"): Stream(grid, species, zeros, w_scr1),
            Port("m_dmcy", "second"): Stream(grid, species, zeros, w_dmcy),
            Port("m_drum", "second"): Stream(grid, species, zeros, w_drum),
        },
    )
    clean = res.streams[Port("clean", "product")]
    discard = res.streams[Port("discard", "product")]
    clean_ash = 100.0 * float(np.dot(clean.solids_by_species_tph, ash) / clean.solids_total_tph)
    disc_ash = 100.0 * float(np.dot(discard.solids_by_species_tph, ash) / discard.solids_total_tph)
    # Publicado (King Tabela 10.5 / Fig. 10.16):
    # Clean coal = 78.4 t/h (5.43% ash), Discard = 21.6 t/h (42.0% ash)
    assert clean.solids_total_tph == pytest.approx(78.4, rel=0.002)
    assert clean_ash == pytest.approx(5.43, abs=0.02)
    assert discard.solids_total_tph == pytest.approx(21.6, rel=0.005)
    assert disc_ash == pytest.approx(42.0, abs=0.1)


def test_king_example_10_6_taconite_gmil_wdm2_cyca() -> None:
    """Exemplo 10.6 (Fig. 10.22): circuito fechado GMIL + WDM2 + CYCA (sem liberação A-M)."""
    sizes = [
        9.6000e-3,
        6.7882e-3,
        4.8000e-3,
        3.3941e-3,
        2.4000e-3,
        1.6971e-3,
        1.2000e-3,
        8.4853e-4,
        6.0000e-4,
        4.2426e-4,
        3.0000e-4,
        2.1213e-4,
        1.5000e-4,
        1.0607e-4,
        7.5000e-5,
        5.3033e-5,
        3.7500e-5,
        2.6517e-5,
        1.8750e-5,
        1.3258e-5,
        9.3750e-6,
        6.6291e-6,
        4.6875e-6,
        3.3146e-6,
        2.3438e-6,
    ]
    grid = _grid_from_m(sizes)
    mag_vol = (0.0, 0.05, 0.15, 0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 0.85, 0.95, 1.0)
    dens = (2.65, 2.768, 3.003, 3.238, 3.473, 3.708, 3.943, 4.178, 4.413, 4.648, 4.883, 5.0)
    species = tuple(Species(f"g_{j + 1}", dens[j]) for j in range(12))
    # Alimentação representativa com classes liberadas e mistas
    s_fracs = np.linspace(0.08, 0.01, 25)
    s_fracs /= s_fracs.sum()
    g_fracs = np.array([0.25, 0.05, 0.05, 0.05, 0.05, 0.05, 0.05, 0.05, 0.05, 0.05, 0.05, 0.25])
    feed = Stream(grid, species, np.outer(s_fracs, g_fracs) * 300.0, 300.0)

    units: dict[str, Equipment[Any]] = {
        "m1": Mixer(MixerParams(n_inputs=2)),
        "gmil": AustinBallMill(
            AustinBallMillParams(
                residence_min=4.0,
                a_per_min=1.441,
                alpha=1.213,
                mu_mm=5.46,
                lambda_sel=5.06,
                beta=0.50,
                gamma=1.329,
                delta=0.0,
                phi5=0.599,
            )
        ),
        "wdm2": WetDrumMagnetic(
            WetDrumMagneticParams(
                sharpness_index=0.8926,
                gv50=0.09,
                bypass_fraction=0.466,
                bypass_size_coeff=56.0,
                water_to_tailings=0.784,
                magnetic_grade_by_species=mag_vol,
            )
        ),
        "cyca": DensityClassifier(
            DensityClassifierParams(
                bypass_fraction=0.0865,
                sharpness_index=0.6058,
                d50_um=123.0,
                density_exponent=0.80,
                partition_model="logistic",
            )
        ),
    }
    conns = (
        Connection(Port("m1", "product"), Port("gmil", "feed")),
        Connection(Port("gmil", "product"), Port("wdm2", "feed")),
        Connection(Port("wdm2", "concentrate"), Port("cyca", "feed")),
        Connection(Port("cyca", "underflow"), Port("m1", "second")),
    )
    res = solve_circuit(units, conns, {Port("m1", "first"): feed})
    tails = res.streams[Port("wdm2", "tailings")]
    of = res.streams[Port("cyca", "overflow")]
    assert tails.solids_total_tph + of.solids_total_tph == pytest.approx(300.0, rel=1e-4)
    # Rejeito magnético é enriquecido em ganga (g_1) e overflow tem P80 fino
    assert tails.solids_by_species_tph[0] / tails.solids_total_tph > 0.70
    of_p80 = grid.size_at_passing(of.solids_by_size_tph, 0.8)
    assert of_p80 is not None
    assert of_p80 < 150.0


def test_king_example_10_iron_ore_reichert_cones() -> None:
    """Example10-IronOreConcentrator: 3 cones de Reichert (4DSV) em circuito fechado."""
    sizes = [
        5.0000e-3,
        3.5355e-3,
        2.5000e-3,
        1.7678e-3,
        1.2500e-3,
        8.8388e-4,
        6.2500e-4,
        4.4194e-4,
        3.1250e-4,
        2.2097e-4,
    ]
    s_fracs = [
        1.2043e-2,
        9.7711e-2,
        2.2148e-1,
        2.4420e-1,
        1.8323e-1,
        1.1237e-1,
        6.2270e-2,
        3.2783e-2,
        1.6813e-2,
        1.7096e-2,
    ]
    g_rows = [
        [0.10, 0.40, 0.30, 0.19, 0.01],
        [0.10, 0.40, 0.30, 0.19, 0.01],
        [0.10, 0.40, 0.30, 0.19, 0.01],
        [0.30, 0.20, 0.30, 0.15, 0.05],
        [0.40, 0.25, 0.10, 0.20, 0.05],
        [0.50, 0.25, 0.05, 0.10, 0.10],
        [0.50, 0.25, 0.05, 0.10, 0.10],
        [0.60, 0.20, 0.00, 0.10, 0.10],
        [0.60, 0.20, 0.00, 0.10, 0.10],
        [0.60, 0.20, 0.00, 0.10, 0.10],
    ]
    dens = (2.70, 2.93, 3.55, 4.57, 5.20)
    mag_m = np.array([0.0, 0.163, 0.498, 0.851, 1.0])
    grid = _grid_from_m(sizes)
    species = tuple(Species(f"g_{j + 1}", dens[j]) for j in range(5))
    tph = 27.78 * 3.6
    feed = Stream(
        grid, species, (np.array(s_fracs)[:, None] * np.array(g_rows)) * tph, tph * 40.0 / 60.0
    )
    units: dict[str, Equipment[Any]] = {
        "m4": Mixer(MixerParams(n_inputs=2)),
        "c1": ReichertCone(
            ReichertConeParams(
                stratification_alpha=0.002,
                configuration="4DSV",
                slot_positions=(1.0, 1.0, 1.0, 1.0),
                middling_stages=0,
            )
        ),
        "c2": ReichertCone(
            ReichertConeParams(
                stratification_alpha=0.002,
                configuration="4DSV",
                slot_positions=(5.0, 9.0, 1.0, 1.0),
                middling_stages=0,
            )
        ),
        "c3": ReichertCone(
            ReichertConeParams(
                stratification_alpha=0.002,
                configuration="4DSV",
                slot_positions=(5.0, 1.0, 1.0, 1.0),
                middling_stages=0,
            )
        ),
        "m5": Mixer(MixerParams(n_inputs=3)),
    }
    conns = (
        Connection(Port("m4", "product"), Port("c1", "feed")),
        Connection(Port("c1", "concentrate"), Port("c3", "feed")),
        Connection(Port("c1", "tailings"), Port("m5", "first")),
        Connection(Port("c3", "tailings"), Port("m5", "second")),
        Connection(Port("c2", "middlings"), Port("m5", "input_3")),
        Connection(Port("m5", "product"), Port("c2", "feed")),
        Connection(Port("c2", "concentrate"), Port("m4", "second")),
    )
    res = solve_circuit(units, conns, {Port("m4", "first"): feed})
    conc = res.streams[Port("c3", "concentrate")]
    tails = res.streams[Port("c2", "tailings")]
    feed_mag = float(np.dot(feed.solids_by_species_tph, mag_m) / feed.solids_total_tph)
    conc_mag = float(np.dot(conc.solids_by_species_tph, mag_m) / conc.solids_total_tph)
    tails_mag = float(np.dot(tails.solids_by_species_tph, mag_m) / tails.solids_total_tph)
    assert conc.solids_total_tph + tails.solids_total_tph == pytest.approx(tph, rel=1e-4)
    assert conc_mag > feed_mag > tails_mag
    assert 100.0 * conc_mag == pytest.approx(44.7, abs=1.0)


# ---------------------------------------------------------------------------
# Testes físicos e de cobertura dos demais modelos adicionados
# ---------------------------------------------------------------------------
GRID7 = SizeGrid((2000, 1000, 500, 250, 125, 63))
SPECIES2 = (Species("hematite", 5.0), Species("quartz", 2.65))
FEED7 = Stream(
    GRID7,
    SPECIES2,
    np.array([[10.0, 6], [20, 12], [25, 15], [20, 12], [12, 8], [8, 5], [5, 2]]),
    240.0,
)


def test_concha_almendra_settling_velocity_and_elutriator() -> None:
    v_sphere = terminal_settling_velocity_m_s(500e-6, 5000.0, 1000.0, 0.001, 1.0)
    v_nonsphere = terminal_settling_velocity_m_s(500e-6, 5000.0, 1000.0, 0.001, 0.75)
    v_quartz = terminal_settling_velocity_m_s(500e-6, 2650.0, 1000.0, 0.001, 1.0)
    assert v_sphere > v_nonsphere > 0
    assert v_sphere > v_quartz > 0
    assert terminal_settling_velocity_m_s(500e-6, 800.0, 1000.0) < 0

    elut = Elutriator(ElutriatorParams(**Elutriator.example_params(7)))
    out = elut.calculate({"feed": FEED7})
    # Hematita (mais densa) sedimenta mais para o underflow que quartzo
    hem_rec = out["underflow"].solids_by_species_tph[0] / FEED7.solids_by_species_tph[0]
    qtz_rec = out["underflow"].solids_by_species_tph[1] / FEED7.solids_by_species_tph[1]
    assert hem_rec > qtz_rec


def test_kinetic_screen_and_karra_wet_screening() -> None:
    kscn = KineticScreen(KineticScreenParams(**KineticScreen.example_params(7)))
    out = kscn.calculate({"feed": FEED7})
    assert out["oversize"].solids_total_tph + out["undersize"].solids_total_tph == pytest.approx(
        FEED7.solids_total_tph
    )
    assert kscn.indicators({"feed": FEED7})["Comprimento congestionado Lc (m)"] > 0

    wet_karra = KarraScreen(
        KarraScreenParams(**{**KarraScreen.example_params(7), "wet_screening": True})
    )
    dry_karra = KarraScreen(KarraScreenParams(**KarraScreen.example_params(7)))
    assert (
        wet_karra.indicators({"feed": FEED7})["Capacidade corrigida (t/h·m²)"]
        >= dry_karra.indicators({"feed": FEED7})["Capacidade corrigida (t/h·m²)"]
    )


def test_comminution_models_sag_crushers_hpgr_and_gmil_grate() -> None:
    # AustinBallMill com pós-classificação na grelha e overfilling
    gmil = AustinBallMill(
        AustinBallMillParams(
            **{
                **AustinBallMill.example_params(7),
                "allow_overfilling": True,
                "grate_model": "rosin_rammler",
                "grate_d50_um": 500.0,
                "grate_si": 0.65,
            }
        )
    )
    p_gmil = gmil.calculate({"feed": FEED7})["product"]
    assert p_gmil.solids_total_tph == pytest.approx(FEED7.solids_total_tph)
    assert p_gmil.solids_by_size_tph[0] < FEED7.solids_by_size_tph[0]

    # SAGM com malha grossa (pebbles + bolas)
    sag_grid = SizeGrid((100000, 50000, 25000, 12500, 6300, 3150, 1500, 750))
    sag_feed = Stream(
        sag_grid,
        SPECIES2,
        np.array(
            [[30.0, 15], [25, 12], [20, 10], [15, 8], [10, 5], [8, 4], [6, 3], [5, 2], [4, 2]]
        ),
        120.0,
    )
    sag = SagMill(SagMillParams(**SagMill.example_params(9)))
    p_sag = sag.calculate({"feed": sag_feed})["product"]
    ind_sag = sag.indicators({"feed": sag_feed})
    assert p_sag.solids_total_tph == pytest.approx(sag_feed.solids_total_tph)
    assert ind_sag["Potência líquida Austin (kW)"] > 0
    assert ind_sag["Potência líquida Morrell (kW)"] > 0
    assert ind_sag["Potência líquida Austin (kW)"] == pytest.approx(4663.236313)
    assert ind_sag["Energia específica (kWh/t)"] == pytest.approx(25.343676)
    assert p_sag.solids_by_species_tph == pytest.approx(sag_feed.solids_by_species_tph)
    assert p_sag.water_tph == pytest.approx(sag_feed.water_tph)

    # Britadores CRSH (standard & short_head), JAW1, GYRA e HPGR
    for unit in (
        CssConeCrusher(CssConeCrusherParams(**CssConeCrusher.example_params(7))),
        CssConeCrusher(
            CssConeCrusherParams(
                **{**CssConeCrusher.example_params(7), "crusher_type": "short_head"}
            )
        ),
        JawCrusher(JawCrusherParams(**JawCrusher.example_params(7))),
        GyratoryCrusher(GyratoryCrusherParams(**GyratoryCrusher.example_params(7))),
        TwoZoneHpgr(TwoZoneHpgrParams(**TwoZoneHpgr.example_params(7))),
    ):
        prod = unit.calculate({"feed": FEED7})["product"]
        assert prod.solids_by_species_tph == pytest.approx(FEED7.solids_by_species_tph)
        assert prod.solids_by_size_tph[0] <= FEED7.solids_by_size_tph[0] + 1e-9
        assert unit.indicators({"feed": FEED7})


def test_kynch_thickener_normal_multiterm_and_overload_plus_filter() -> None:
    # Operação normal (1 termo Wilhelm-Naide)
    kync = KynchThickener(KynchThickenerParams(**KynchThickener.example_params(7)))
    out = kync.calculate({"feed": FEED7})
    assert out["overflow"].solids_total_tph == pytest.approx(0.0)
    assert out["underflow"].solids_total_tph == pytest.approx(FEED7.solids_total_tph)
    assert not kync.warnings({"feed": FEED7})

    # 2 termos Wilhelm-Naide
    kync2 = KynchThickener(
        KynchThickenerParams(
            diameter_m=30.0,
            terminal_velocity_m_s=0.003,
            alpha_terms=(12.0, 80.0),
            beta_terms=(1.8, 3.2),
        )
    )
    out2 = kync2.calculate({"feed": FEED7})
    assert out2["underflow"].solids_total_tph + out2["overflow"].solids_total_tph == pytest.approx(
        FEED7.solids_total_tph
    )

    # Sobrecarga (diâmetro pequeno -> arraste de sólidos ao overflow + aviso)
    small = KynchThickener(
        KynchThickenerParams(
            diameter_m=3.0,
            terminal_velocity_m_s=0.001,
            alpha_terms=(25.0,),
            beta_terms=(2.2,),
        )
    )
    out_ov = small.calculate({"feed": FEED7})
    assert out_ov["overflow"].solids_total_tph > 0
    assert any("sobrecarregado" in w for w in small.warnings({"feed": FEED7}))

    # Filtro
    filt = VacuumFilter(VacuumFilterParams(cake_solids_percent=90.0, solids_recovery=0.99))
    f_out = filt.calculate({"feed": FEED7})
    assert filt.indicators({"feed": FEED7})["Umidade da torta (%)"] == pytest.approx(10.0)
    assert f_out["cake"].solids_total_tph + f_out["filtrate"].solids_total_tph == pytest.approx(
        FEED7.solids_total_tph
    )


def test_gravity_magnetic_flotation_and_pump_models() -> None:
    # BaumJig, ShakingTable, ThreeProductSpiral, KnelsonConcentrator, JonesWhims
    for unit, heavy_port in (
        (BaumJig(BaumJigParams(cutpoint_density_t_m3=3.5)), "sinks"),
        (ShakingTable(ShakingTableParams(cutpoint_density_t_m3=3.5)), "concentrate"),
        (
            ThreeProductSpiral(
                ThreeProductSpiralParams(
                    inner_splitter=0.45, outer_splitter=0.70, units_in_parallel=40
                )
            ),
            "concentrate",
        ),
        (
            KnelsonConcentrator(KnelsonConcentratorParams(**KnelsonConcentrator.example_params(7))),
            "concentrate",
        ),
        (JonesWhims(JonesWhimsParams(**JonesWhims.example_params(7))), "concentrate"),
    ):
        out = unit.calculate({"feed": FEED7})
        assert sum(s.solids_total_tph for s in out.values()) == pytest.approx(
            FEED7.solids_total_tph
        )
        assert sum(s.water_tph for s in out.values()) == pytest.approx(FEED7.water_tph)
        heavy = out[heavy_port]
        assert heavy.solids_by_species_tph[0] / max(heavy.solids_total_tph, 1e-9) > (
            FEED7.solids_by_species_tph[0] / FEED7.solids_total_tph
        )

    # Flotação Klimpel e King (quartzo flota mais que hematita na flotação reversa)
    for flot in (
        KlimpelFlotation(KlimpelFlotationParams(**KlimpelFlotation.example_params(7))),
        KingFlotation(KingFlotationParams(**KingFlotation.example_params(7))),
    ):
        out = flot.calculate({"feed": FEED7})
        assert out["froth"].solids_total_tph + out["tails"].solids_total_tph == pytest.approx(
            FEED7.solids_total_tph
        )
        assert out["froth"].water_tph + out["tails"].water_tph == pytest.approx(FEED7.water_tph)
        qtz_rec = out["froth"].solids_by_species_tph[1] / FEED7.solids_by_species_tph[1]
        hem_rec = out["froth"].solids_by_species_tph[0] / FEED7.solids_by_species_tph[0]
        assert qtz_rec > hem_rec
        assert flot.indicators({"feed": FEED7})

    # Bomba de polpa
    pump = SlurryPump(
        SlurryPumpParams(target_solids_percent=30.0, head_m=20.0, pump_efficiency=0.7)
    )
    p_out = pump.calculate({"feed": FEED7})["product"]
    assert p_out.solids_total_tph == pytest.approx(FEED7.solids_total_tph)
    assert p_out.water_tph == pytest.approx(FEED7.water_tph)
    p_ind = pump.indicators({"feed": FEED7})
    assert p_ind["Potência no eixo (kW)"] > 0
    assert p_ind["Água de diluição sugerida (t/h)"] > 0
    assert any("adicione" in w for w in pump.warnings({"feed": FEED7}))
