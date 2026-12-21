import pytest

from coreminer.design.metrics import iron_balance_error_tph, max_fe_grade_percent, product_metrics
from coreminer.example import iron_ore_project
from coreminer.project import (
    FeedSpec,
    PortRef,
    Project,
    SimulationResult,
    SpeciesSpec,
    UnitSpec,
    simulate,
)
from design_fixtures import itabirito_request


def _splitter(fe: tuple[float | None, float | None] = (60.0, 0.0)) -> Project:
    return Project(
        apertures_um=[200.0, 100.0],
        species=[
            SpeciesSpec(id="A", density_t_m3=5.0, fe_percent=fe[0], sio2_percent=0.0),
            SpeciesSpec(id="B", density_t_m3=2.6, fe_percent=fe[1], sio2_percent=100.0),
        ],
        units=[UnitSpec(id="div", type="core.splitter", params={"fraction_to_first": 0.4})],
        connections=[],
        feeds=[
            FeedSpec(
                target=PortRef(unit="div", port="feed"),
                solids_tph=[[60.0, 40.0], [0.0, 0.0], [0.0, 0.0]],
                water_tph=50.0,
            )
        ],
    )


def test_max_fe_grade_is_richest_species() -> None:
    assert max_fe_grade_percent(itabirito_request().species) == pytest.approx(69.9)


def test_metrics_on_known_stream() -> None:
    project = _splitter()
    metrics = product_metrics(project, simulate(project), PortRef(unit="div", port="first"))
    # Alimentação: A 60 t/h (60 % Fe) + B 40 t/h (SiO2 100 %) = 100 t/h, Fe = 36 t/h.
    # "first" leva 40 %: A 24 + B 16 = 40 t/h; Fe = 24 * 0,60 = 14,4 t/h.
    # Teor Fe = 14,4/40 = 36 %; SiO2 = 16/40 = 40 %;
    # recuperação de Fe = 14,4/36 = 40 %; recuperação mássica = 40/100 = 40 %.
    assert metrics.fe_grade_percent == pytest.approx(36.0)
    assert metrics.sio2_grade_percent == pytest.approx(40.0)
    assert metrics.fe_recovery_percent == pytest.approx(40.0)
    assert metrics.mass_recovery_percent == pytest.approx(40.0)
    assert metrics.comminution_energy_kwh_t is None


def test_iron_balance_closes_on_example_iron_ore() -> None:
    project = iron_ore_project()
    result = simulate(project)
    grades = [s.fe_percent or 0.0 for s in project.species]
    fed = sum(
        row[i] * grades[i] / 100
        for f in project.feeds
        for row in f.solids_tph
        for i in range(len(grades))
    )
    assert iron_balance_error_tph(project, result) <= 1e-6 * fed


def test_metrics_reject_unknown_port() -> None:
    project = _splitter()
    with pytest.raises(ValueError, match="não encontrada"):
        product_metrics(project, simulate(project), PortRef(unit="div", port="nada"))


def test_metrics_reject_species_without_grades() -> None:
    project = _splitter(fe=(None, 0.0))
    with pytest.raises(ValueError, match="teores"):
        product_metrics(project, simulate(project), PortRef(unit="div", port="first"))


def _with_product(project: Project, solids: list[float]) -> tuple[SimulationResult, PortRef]:
    """Resultado em que a saída `first` é trocada por uma mistura escolhida à mão."""
    result = simulate(project)
    port = PortRef(unit="div", port="first")
    streams = [
        s.model_copy(update={"solids_by_species_tph": solids, "solids_tph": sum(solids)})
        if s.source == port
        else s
        for s in result.streams
    ]
    return result.model_copy(update={"streams": streams}), port


def test_fe_recovery_differs_from_mass_recovery() -> None:
    project = _splitter()
    result, port = _with_product(project, [30.0, 10.0])
    metrics = product_metrics(project, result, port)
    # Fe alimentado = 60 * 0,60 = 36 t/h. Produto: Fe = 30 * 0,60 = 18 t/h; SiO2 = 10 t/h; 40 t/h.
    # Teor Fe = 18/40 = 45 %; SiO2 = 10/40 = 25 %; recuperação de Fe = 18/36 = 50 %;
    # recuperação mássica = 40/100 = 40 %.
    assert metrics.fe_grade_percent == pytest.approx(45.0)
    assert metrics.sio2_grade_percent == pytest.approx(25.0)
    assert metrics.fe_recovery_percent == pytest.approx(50.0)
    assert metrics.mass_recovery_percent == pytest.approx(40.0)


def test_recoveries_use_the_sum_of_all_feeds() -> None:
    project = _splitter()
    project.units.append(
        UnitSpec(id="div2", type="core.splitter", params={"fraction_to_first": 0.5})
    )
    project.feeds.append(
        FeedSpec(
            target=PortRef(unit="div2", port="feed"),
            solids_tph=[[20.0, 0.0], [0.0, 0.0], [0.0, 0.0]],
            water_tph=0.0,
        )
    )
    result, port = _with_product(project, [30.0, 10.0])
    metrics = product_metrics(project, result, port)
    # Alimentação fresca: A 80 + B 40 = 120 t/h; Fe = 80 * 0,60 = 48 t/h.
    # Recuperação de Fe = 18/48 = 37,5 %; mássica = 40/120 = 33,33 %.
    assert metrics.fe_recovery_percent == pytest.approx(37.5)
    assert metrics.mass_recovery_percent == pytest.approx(100 / 3)


def test_iron_balance_ignores_non_product_streams() -> None:
    project = _splitter()
    result = simulate(project)
    extra = result.streams[0].model_copy(
        update={"is_product": False, "solids_by_species_tph": [99.0, 99.0]}
    )
    noisy = result.model_copy(update={"streams": [*result.streams, extra]})
    assert iron_balance_error_tph(project, noisy) == pytest.approx(
        iron_balance_error_tph(project, result)
    )


def test_metrics_reject_feed_without_iron() -> None:
    project = _splitter(fe=(0.0, 0.0))
    with pytest.raises(ValueError, match="Fe"):
        product_metrics(project, simulate(project), PortRef(unit="div", port="first"))
