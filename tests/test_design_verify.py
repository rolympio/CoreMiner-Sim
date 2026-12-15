from functools import cache
from typing import Any

import pytest

import coreminer.design.optimize as optimize
from coreminer.design.cyclone import size_cyclone_battery
from coreminer.design.optimize import design_grinding
from coreminer.design.schema import DesignRequest, DesignResult, Sourced
from coreminer.project import PortRef, Project, SimulationResult, SpeciesSpec, simulate
from coreminer.solver.fixed_point import ConvergenceError

# Busca curta nos testes (o padrão de design_grinding, 8 e 25, leva ~36 s); a mesma de
# test_design_optimize.
FAST: dict[str, Any] = {"popsize": 5, "maxiter": 8}
BATTERY = "classification.cyclone_battery"


def _request() -> DesignRequest:
    # Mesmo caso de test_design_optimize: 100 t/h, F80 = 1000 µm, Wi 12 kWh/t (origem D).
    return DesignRequest(
        apertures_um=[1000.0, 500.0, 250.0, 125.0, 63.0],
        species=[SpeciesSpec(id="minério", density_t_m3=3.5)],
        feed_solids_tph=[[20.0], [25.0], [20.0], [15.0], [12.0], [8.0]],
        feed_solids_percent=70.0,
        bond_wi_kwh_t=Sourced(value=12.0, origin="D"),
        target_p80_um=150.0,
    )


@cache
def _designed() -> DesignResult:
    return design_grinding(_request(), **FAST)


def _overflow_p80(project: Project) -> float | None:
    sim = simulate(project)
    port = PortRef(unit="ciclone", port="overflow")
    return next(s.p80_um for s in sim.streams if s.source == port)


def test_final_project_is_resimulated_with_plitt_battery() -> None:
    request = _request()
    result = _designed()
    assert result.status == "ok", result.diagnosis
    assert result.project is not None
    assert result.mill is not None
    assert result.cyclones is not None
    units = {u.id: u for u in result.project.units}
    assert units["ciclone"].type == BATTERY
    assert units["ciclone"].params["units_in_parallel"] == result.cyclones.n_units
    assert units["ciclone"].params["cyclone_cm"] == pytest.approx(result.cyclones.params.cyclone_cm)
    assert units["moinho"].type == "grinding.ball_mill_hf"
    power = units["moinho"].params["power_kw"]
    assert result.mill.absorbed_power_kw == pytest.approx(power)
    assert result.specific_energy_kwh_t == pytest.approx(power / 100.0)
    assert result.bond_check_kwh_t is not None
    low, high = optimize.PRESSURE_BAND_KPA
    assert low <= result.cyclones.pressure_kpa <= high
    assert result.achieved_p80_um is not None
    assert abs(result.achieved_p80_um / request.target_p80_um - 1) <= request.p80_tolerance
    assert _overflow_p80(result.project) == pytest.approx(result.achieved_p80_um)
    assert result.circulating_load_percent is not None
    assert 0 < result.circulating_load_percent <= optimize.MAX_CIRCULATING_LOAD_PERCENT
    assert any("Plitt" in text for text in result.experimental)


def test_correction_loop_converges(monkeypatch: pytest.MonkeyPatch) -> None:
    # Ponto de partida conhecido (varredura): 1100 kW, corte 130 µm e 60% de sólidos dão
    # P80 ~142 µm com a bateria Plitt na primeira tentativa, fora dos 2%; o laço corrige.
    request = _request()
    targets: list[float] = []

    def spy(feed: Any, target_d50c_um: float, **kwargs: Any) -> Any:
        targets.append(target_d50c_um)
        return size_cyclone_battery(feed, target_d50c_um, **kwargs)

    monkeypatch.setattr(optimize, "size_cyclone_battery", spy)
    budget = optimize._Budget(optimize.MAX_CORRECTIONS)
    confirmed = optimize._confirm(request, 1100.0, 130.0, 60.0, budget)
    assert not isinstance(confirmed, str), confirmed
    assert 1 < len(targets) <= optimize.MAX_CORRECTIONS
    assert targets[-1] > targets[0]  # P80 fino demais: o corte sobe
    assert abs(confirmed.point.p80_um / request.target_p80_um - 1) <= request.p80_tolerance
    assert _overflow_p80(confirmed.project) == pytest.approx(confirmed.point.p80_um)


def test_project_exports_and_reopens() -> None:
    result = _designed()
    assert result.project is not None
    reopened = Project.model_validate_json(result.project.model_dump_json())
    assert reopened == result.project
    assert _overflow_p80(reopened) == pytest.approx(result.achieved_p80_um)


def test_unconverged_final_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    # A busca roda de verdade; só a simulação final, com a bateria Plitt, não converge.
    def no_battery(project: Project) -> SimulationResult:
        if any(u.type == BATTERY for u in project.units):
            raise ConvergenceError("reciclo não convergiu (teste)")
        return simulate(project)

    monkeypatch.setattr(optimize, "simulate", no_battery)
    result = design_grinding(_request(), **FAST)
    assert result.status == "infeasible"
    assert result.project is None
    assert any("convergiu" in text for text in result.diagnosis)
