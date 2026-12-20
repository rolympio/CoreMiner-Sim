import pytest

from coreminer.design.metrics import iron_balance_error_tph, max_fe_grade_percent, product_metrics
from coreminer.example import iron_ore_project
from coreminer.project import FeedSpec, PortRef, Project, SpeciesSpec, UnitSpec, simulate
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
