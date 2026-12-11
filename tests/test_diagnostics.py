from collections.abc import Callable

import pytest

from coreminer.calibration import calibrate_cyclone
from coreminer.equipment import load_equipment_types
from coreminer.equipments.cyclones import PlittCycloneParams
from coreminer.example import example_project, iron_ore_project, pelletizing_project
from coreminer.project import Measurement, PortRef, Project, simulate
from coreminer.solver.circuit import UnitError
from coreminer.solver.fixed_point import ConvergenceError


def _single(kind: str, apertures: list[float]) -> Project:
    n = len(apertures) + 1
    return Project.model_validate(
        {
            "apertures_um": apertures,
            "species": [{"id": "m", "density_t_m3": 3.5}],
            "units": [
                {"id": "u", "type": kind, "params": load_equipment_types()[kind].example_params(n)}
            ],
            "connections": [],
            "feeds": [
                {
                    "target": {"unit": "u", "port": "feed"},
                    "solids_tph": [[10.0]] * n,
                    "water_tph": 50,
                }
            ],
        }
    )


@pytest.mark.parametrize(
    ("kind", "message"),
    [
        ("comminution.whiten_crusher", "não alterou a granulometria"),
        ("classification.screen", "não separou por tamanho"),
    ],
)
def test_warns_about_inert_equipment(kind: str, message: str) -> None:
    # K1 de 6 mm e corte de 8 mm numa malha que termina em 1,4 mm.
    result = simulate(_single(kind, [1414, 1000, 500, 250, 125]))
    assert any(message in w for w in result.warnings)


@pytest.mark.parametrize("build", [example_project, iron_ore_project, pelletizing_project])
def test_examples_have_no_warnings(build: Callable[[], Project]) -> None:
    assert simulate(build()).warnings == []


def test_negative_feed_says_negative() -> None:
    project = example_project()
    project.feeds[0].solids_tph[0] = [-1.0]
    with pytest.raises(UnitError, match="negativa"):
        simulate(project)


def test_recycle_without_exit_points_to_the_loop() -> None:
    data = example_project().model_dump()
    data["units"][2]["params"] = {"d50c_um": 1, "sharpness": 8, "water_to_underflow": 0.2}
    data["units"].append({"id": "div", "type": "core.splitter", "params": {"fraction_to_first": 1}})
    data["connections"][3] = {
        "source": {"unit": "ciclone", "port": "underflow"},
        "target": {"unit": "div", "port": "feed"},
    }
    data["connections"].append(
        {
            "source": {"unit": "div", "port": "first"},
            "target": {"unit": "misturador", "port": "second"},
        }
    )
    with pytest.raises(ConvergenceError, match="laço fechado em"):
        simulate(Project.model_validate(data))


def _measured(passing: list[float]) -> Project:
    project = example_project()
    cyclone = next(u for u in project.units if u.id == "ciclone")
    cyclone.type = "grinding.plitt_cyclone"
    cyclone.params = load_equipment_types()[cyclone.type].example_params(6)
    project.measurements = [
        Measurement(source=PortRef(unit="ciclone", port="underflow"), passing_percent=passing)
    ]
    return project


def test_calibration_flags_implausible_factors() -> None:
    # Underflow quase sem finos: só se ajusta com nitidez no limite.
    found = calibrate_cyclone(_measured([40, 15, 2, 0.1, 0]), "ciclone", 0.3)
    assert "pouco plausíveis" in found.warning


def test_calibration_refuses_a_worse_fit(monkeypatch: pytest.MonkeyPatch) -> None:
    project = _measured([90, 70, 45, 25, 10])

    def bad(initial: PlittCycloneParams, _: object) -> PlittCycloneParams:
        return initial.model_copy(update={"d50_factor": 20.0})

    start = calibrate_cyclone(project, "ciclone", 0.3).params
    next(u for u in project.units if u.id == "ciclone").params = start.model_dump()
    monkeypatch.setattr("coreminer.calibration.fit_plitt_factors", bad)
    with pytest.raises(UnitError, match="recusada"):
        calibrate_cyclone(project, "ciclone", 0.3)
