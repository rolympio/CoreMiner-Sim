import numpy as np
import pytest
from pydantic import ValidationError

from coreminer.calibration import CycloneObservation, fit_plitt_factors
from coreminer.equipments.cyclones import (
    PartitionCyclone,
    PartitionCycloneParams,
    PlittCyclone,
    PlittCycloneParams,
)
from coreminer.equipments.grinding import BallMill, BallMillParams
from coreminer.sizing import SizeGrid
from coreminer.stream import Species, Stream

GRID = SizeGrid((200, 100))
ORE = (Species("ore", 3.5),)
FEED = Stream(GRID, ORE, np.array([[60.0], [30], [10]]), 40)
MILL = BallMillParams(
    selection_per_h=(2, 1, 0), breakage=((0, 0, 0), (0.7, 0, 0), (0.3, 1, 0)), residence_h=0.5
)
GEOMETRY = PlittCycloneParams(cyclone_cm=25, inlet_cm=6, vortex_cm=8, apex_cm=5, free_vortex_cm=60)


def test_ball_mill_matches_hand_calculation() -> None:
    out = BallMill(MILL).calculate({"feed": FEED})["product"]
    top = 60 / (1 + 0.5 * 2)  # 30
    middle = (30 + 0.5 * 0.7 * 2 * top) / (1 + 0.5 * 1)  # 34
    assert out.solids_by_size_tph == pytest.approx([top, middle, 100 - top - middle])
    assert out.water_tph == 40


@pytest.mark.parametrize(
    "change",
    [
        {"selection_per_h": (2, 1, 1)},
        {"selection_per_h": (-1, 1, 0)},
        {"breakage": ((0, 0, 0), (0.7, 0, 0), (0.2, 1, 0))},
        {"breakage": ((0, 0.5, 0), (0.7, 0, 0), (0.3, 0.5, 0))},
        {"breakage": ((0, 0), (1, 0))},
    ],
)
def test_ball_mill_rejects_non_conservative_parameters(change: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        BallMillParams.model_validate({**MILL.model_dump(), **change})


def test_ball_mill_rejects_other_grid() -> None:
    other = Stream(SizeGrid((300, 200, 100)), ORE, np.ones((4, 1)), 1)
    with pytest.raises(ValueError, match="classes"):
        BallMill(MILL).calculate({"feed": other})


def test_partition_curve_is_half_at_cut_size() -> None:
    d50 = float(GRID.representative_um[1])
    cyclone = PartitionCyclone(
        PartitionCycloneParams(d50c_um=d50, sharpness=2, water_to_underflow=0.2)
    )
    out = cyclone.calculate({"feed": FEED})
    assert out["underflow"].solids_tph[1, 0] == pytest.approx(30 * (0.2 + 0.8 * 0.5))
    assert out["underflow"].solids_tph + out["overflow"].solids_tph == pytest.approx(
        FEED.solids_tph
    )
    assert out["underflow"].water_tph == pytest.approx(8)


def test_plitt_performance_regression() -> None:
    # Transcrição das equações publicadas, avaliada à parte; não é validação de planta.
    p = PlittCyclone(GEOMETRY).performance(FEED)
    q = (100 / 3.5 + 40) * 1000 / 60
    cv = 100 * (100 / 3.5) / (100 / 3.5 + 40)
    assert p.feed_l_min == pytest.approx(q)
    assert p.solids_volume_percent == pytest.approx(cv)
    log_d50 = (
        np.log(50.5)
        + 0.46 * np.log(25)
        + 0.6 * np.log(6)
        + 1.21 * np.log(8)
        + 0.063 * cv
        - 0.71 * np.log(5)
        - 0.38 * np.log(60)
        - 0.45 * np.log(q)
        - 0.5 * np.log(2.5)
    )
    assert p.d50c_um == pytest.approx(np.exp(log_d50))
    dp = np.exp(
        np.log(1.88)
        + 1.78 * np.log(q)
        + 0.0055 * cv
        - 0.37 * np.log(25)
        - 0.94 * np.log(6)
        - 0.28 * np.log(60)
        - 0.87 * np.log(25 + 64)
    )
    assert p.pressure_kpa == pytest.approx(dp)
    # A forma em kPa do protótipo (constante 3,28) deve concordar a menos de 0,5%.
    rho_pulp = 140 / (100 / 3.5 + 40)
    s_kpa = (
        3.28
        * (5 / 8) ** 3.31
        * 60**0.54
        * (25 + 64) ** 0.36
        * rho_pulp**0.24
        * np.exp(0.0054 * cv)
        / (dp**0.24 * 25**1.11)
    )
    assert p.volume_to_underflow == pytest.approx(s_kpa / (1 + s_kpa), rel=5e-3)


def test_plitt_conserves_mass_and_accepts_empty_stream() -> None:
    cyclone = PlittCyclone(GEOMETRY)
    out = cyclone.calculate({"feed": FEED})
    assert out["underflow"].solids_tph + out["overflow"].solids_tph == pytest.approx(
        FEED.solids_tph
    )
    assert out["underflow"].water_tph + out["overflow"].water_tph == pytest.approx(40)
    empty = Stream(GRID, ORE, np.zeros((3, 1)), 0)
    assert cyclone.calculate({"feed": empty})["overflow"].solids_total_tph == 0
    with pytest.raises(ValueError, match="densos"):
        cyclone.calculate({"feed": Stream(GRID, ORE, np.zeros((3, 1)), 10)})


def test_calibration_recovers_synthetic_factors() -> None:
    truth = GEOMETRY.model_copy(
        update={"d50_factor": 1.3, "split_factor": 0.8, "sharpness_factor": 1.2}
    )
    under = PlittCyclone(truth).calculate({"feed": FEED})["underflow"]
    observation = CycloneObservation(
        FEED,
        tuple(under.solids_by_size_tph / under.solids_total_tph),
        under.water_tph / FEED.water_tph,
    )
    fitted = fit_plitt_factors(GEOMETRY, [observation])
    assert fitted.d50_factor == pytest.approx(1.3, rel=1e-3)
    assert fitted.split_factor == pytest.approx(0.8, rel=1e-3)
    assert fitted.sharpness_factor == pytest.approx(1.2, rel=1e-3)
    with pytest.raises(ValueError, match="Campanha"):
        fit_plitt_factors(GEOMETRY, [])
    with pytest.raises(ValueError, match="pressão"):
        fit_plitt_factors(GEOMETRY, [CycloneObservation(FEED, (0.5, 0.3, 0.2), 0.3, -10.0)])


def test_fit_plitt_handles_zero_underflow_solids(monkeypatch: pytest.MonkeyPatch) -> None:
    empty_under = Stream(GRID, ORE, np.zeros((3, 1)), 12.0)
    real_calc = PlittCyclone.calculate
    calls = 0

    def flaky(self: PlittCyclone, inputs: object) -> dict[str, Stream]:
        nonlocal calls
        calls += 1
        out = real_calc(self, inputs)  # type: ignore[arg-type]
        if calls == 1:
            return {**out, "underflow": empty_under}
        return out

    monkeypatch.setattr(PlittCyclone, "calculate", flaky)
    under = real_calc(PlittCyclone(GEOMETRY), {"feed": FEED})["underflow"]
    obs = CycloneObservation(
        FEED,
        tuple(under.solids_by_size_tph / under.solids_total_tph),
        under.water_tph / FEED.water_tph,
    )
    fitted = fit_plitt_factors(GEOMETRY, [obs])
    assert fitted.d50_factor > 0


@pytest.mark.parametrize("opening", ["inlet_cm", "vortex_cm", "apex_cm"])
def test_plitt_rejects_opening_as_large_as_the_cyclone(opening: str) -> None:
    with pytest.raises(ValidationError, match="menores"):
        PlittCycloneParams.model_validate({**GEOMETRY.model_dump(), opening: 25})


def test_plitt_pressure_responds_to_feed_flow() -> None:
    cyclone = PlittCyclone(GEOMETRY)
    double = Stream(GRID, ORE, FEED.solids_tph * 2, FEED.water_tph * 2)
    ratio = cyclone.performance(double).pressure_kpa / cyclone.performance(FEED).pressure_kpa
    assert ratio == pytest.approx(2**1.78)


def test_plitt_uses_volumetric_solids_density_for_multispecies() -> None:
    species = (Species("hematita", 5.26), Species("quartzo", 2.65))
    mixed = Stream(GRID, species, np.array([[30.0, 30.0], [15.0, 15.0], [5.0, 5.0]]), 80.0)
    rho_true = mixed.solids_density_t_m3
    assert rho_true is not None
    equivalent = Stream(
        GRID,
        (Species("equivalente", rho_true),),
        mixed.solids_by_size_tph[:, None],
        mixed.water_tph,
    )
    cyclone = PlittCyclone(GEOMETRY)
    assert cyclone.performance(mixed) == pytest.approx(cyclone.performance(equivalent))


def test_cyclone_indicators_expose_effective_d50_and_underflow_solids() -> None:
    part = PartitionCyclone(
        PartitionCycloneParams(d50c_um=100, sharpness=2, water_to_underflow=0.2)
    )
    ind = part.indicators({"feed": FEED})
    expected_d50 = 100 * (np.log(2 * 0.8) / np.log(2)) ** 0.5
    assert ind["d50c (µm)"] == pytest.approx(100)
    assert ind["d50 efetivo (µm)"] == pytest.approx(expected_d50)
    assert ind["Água ao underflow (%)"] == pytest.approx(20.0)
    assert 0 < ind["% sólidos no underflow"] < 100
    assert 0 < ind["Cv no underflow (%)"] < 100

    # Com Rw >= 0,5, E(d) >= 0,5 para todo tamanho: d50 efetivo não é definido.
    high_rw = PartitionCyclone(
        PartitionCycloneParams(d50c_um=100, sharpness=2, water_to_underflow=0.55)
    )
    assert "d50 efetivo (µm)" not in high_rw.indicators({"feed": FEED})
    empty = Stream(GRID, ORE, np.zeros((3, 1)), 0)
    assert part.indicators({"feed": empty}) == {}

    plitt_ind = PlittCyclone(GEOMETRY).indicators({"feed": FEED})
    for key in (
        "Pressão (kPa)",
        "d50c (µm)",
        "d50 efetivo (µm)",
        "Nitidez m",
        "Água ao underflow (%)",
        "% sólidos no underflow",
        "Cv no underflow (%)",
    ):
        assert key in plitt_ind


def test_plitt_warnings_flag_pressure_feed_cv_and_roping() -> None:
    cyclone = PlittCyclone(GEOMETRY)
    empty = Stream(GRID, ORE, np.zeros((3, 1)), 0)
    assert cyclone.warnings({"feed": empty}) == []

    # Vazão típica de um ciclone de 25 cm (~46 m³/h, ~95 kPa, Cv moderado): sem avisos.
    normal = Stream(GRID, ORE, FEED.solids_tph * 0.2, 40.0)
    assert cyclone.warnings({"feed": normal}) == []

    # Pressão muito baixa (< 30 kPa).
    low_flow = Stream(GRID, ORE, FEED.solids_tph * 0.08, 15.0)
    assert any("pressão baixa" in w for w in cyclone.warnings({"feed": low_flow}))

    # Pressão muito alta (> 250 kPa).
    high_flow = Stream(GRID, ORE, FEED.solids_tph * 1.0, 100.0)
    assert any("pressão alta" in w for w in cyclone.warnings({"feed": high_flow}))

    # Polpa muito espessa: Cv na alimentação > 40% e risco de roping (Cv UF > 50%).
    thick = Stream(GRID, ORE, FEED.solids_tph * 1.5, 45.0)
    warnings = cyclone.warnings({"feed": thick})
    assert any("Cv na alimentação" in w for w in warnings)
    assert any("roping" in w for w in warnings)
