from functools import cache
from typing import Any

import pytest

import coreminer.design.optimize as optimize
from coreminer.design.circuit import build_grinding_project
from coreminer.design.energy import bond_specific_energy_kwh_t, feed_f80_um
from coreminer.design.optimize import design_grinding
from coreminer.design.schema import DesignRequest, DesignResult, Sourced
from coreminer.project import (
    PortRef,
    Project,
    SimulationResult,
    SpeciesSpec,
    StreamResult,
    simulate,
)
from coreminer.solver.fixed_point import ConvergenceError

# Busca curta nos testes (o padrão de design_grinding é maior); tempo de execução. Com 4 e 6
# a semente 0 não acha ponto de potência intermediária que a bateria Plitt confirme.
FAST: dict[str, Any] = {"popsize": 5, "maxiter": 8}


def _request(**changes: Any) -> DesignRequest:
    # Alimentação de 6 classes do example.py (100 t/h, F80 = 1000 µm); Wi 12 kWh/t (origem D).
    fields: dict[str, Any] = {
        "apertures_um": [1000.0, 500.0, 250.0, 125.0, 63.0],
        "species": [SpeciesSpec(id="minério", density_t_m3=3.5)],
        "feed_solids_tph": [[20.0], [25.0], [20.0], [15.0], [12.0], [8.0]],
        "feed_solids_percent": 70.0,
        "bond_wi_kwh_t": Sourced(value=12.0, origin="D"),
        "target_p80_um": 150.0,
    }
    return DesignRequest(**(fields | changes))


@cache
def _designed() -> DesignResult:
    return design_grinding(_request(), **FAST)


def _stream(result: SimulationResult, unit: str, port: str) -> StreamResult:
    return next(s for s in result.streams if s.source == PortRef(unit=unit, port=port))


def _project(result: DesignResult) -> Project:
    assert result.status == "ok", result.diagnosis
    assert result.project is not None
    return result.project


def test_hits_target_p80_within_tolerance() -> None:
    request = _request()
    result = _designed()
    sim = simulate(_project(result))
    p80 = _stream(sim, "ciclone", "overflow").p80_um
    assert p80 is not None
    assert abs(p80 / request.target_p80_um - 1) <= request.p80_tolerance
    assert result.achieved_p80_um == pytest.approx(p80)
    assert result.circulating_load_percent is not None
    assert 0 < result.circulating_load_percent <= optimize.MAX_CIRCULATING_LOAD_PERCENT
    assert any("Herbst-Fuerstenau" in text for text in result.experimental)


def test_energy_near_bond_order_of_magnitude() -> None:
    # Hipótese de sanidade (origem D): a energia do modelo HF com cinética de exemplo fica
    # entre 0,5× e 2× a de Bond. Não é validação; só ordem de grandeza.
    request = _request()
    result = _designed()
    f80 = feed_f80_um(request)
    assert f80 is not None
    bond = bond_specific_energy_kwh_t(12.0, f80, request.target_p80_um)
    assert result.bond_check_kwh_t == pytest.approx(bond)
    assert result.specific_energy_kwh_t is not None
    assert 0.5 * bond <= result.specific_energy_kwh_t <= 2.0 * bond


def test_no_grinding_needed_when_feed_finer_than_target() -> None:
    result = design_grinding(_request(target_p80_um=1500.0), **FAST)
    assert result.status == "no_grinding_needed"
    assert result.specific_energy_kwh_t == 0.0
    assert result.mill is None


def test_non_converging_points_are_skipped(monkeypatch: pytest.MonkeyPatch) -> None:
    # Falha determinística em parte do espaço (corte acima de 150 µm, metade grossa da faixa
    # de busca); o ótimo (corte perto de 110 µm) continua alcançável.
    calls = {"failed": 0, "ok": 0}

    def flaky(project: Project) -> SimulationResult:
        cyclone = next(u for u in project.units if u.id == "ciclone")
        # A bateria Plitt final não tem d50c_um nos parâmetros (corte vem da geometria).
        if cyclone.params.get("d50c_um", 0.0) > 150.0:
            calls["failed"] += 1
            raise ConvergenceError("reciclo não convergiu (teste)")
        calls["ok"] += 1
        return simulate(project)

    monkeypatch.setattr(optimize, "simulate", flaky)
    request = _request()
    result = design_grinding(request, **FAST)
    assert calls["failed"] > 0
    assert calls["ok"] > 0
    assert result.status == "ok", result.diagnosis
    assert result.achieved_p80_um is not None
    assert abs(result.achieved_p80_um / request.target_p80_um - 1) <= request.p80_tolerance

    def never(project: Project) -> SimulationResult:
        raise ConvergenceError("nunca converge")

    monkeypatch.setattr(optimize, "simulate", never)
    result = design_grinding(_request(), **FAST)
    assert result.status == "infeasible"
    assert result.diagnosis


def test_mass_and_water_conserved() -> None:
    sim = simulate(_project(_designed()))
    assert sim.global_residual_tph <= 1e-6
    water_in = sum(f.water_tph for f in sim.feeds)
    water_out = sum(s.water_tph for s in sim.streams if s.is_product)
    assert water_out == pytest.approx(water_in, rel=1e-6)


def test_cyclone_feed_solids_percent_follows_dilution_variable() -> None:
    # A água de diluição na caixa é calculada para dar este % de sólidos na alimentação do
    # ciclone; tolerância de 2 pontos percentuais declarada no plano.
    request = _request()
    for percent in (30.0, 45.0, 60.0):
        sim = simulate(build_grinding_project(request, 1000.0, 120.0, percent))
        cyclone_feed = _stream(sim, "caixa", "product")
        assert cyclone_feed.solids_percent == pytest.approx(percent, abs=2.0)


def test_point_over_circulating_load_cap_is_rejected() -> None:
    # Na varredura: corte 80 µm a 600 kW dá ~3200% de carga circulante (acima do limite);
    # a 2000 kW, ~350% (abaixo). Só o primeiro é descartado.
    request = _request()
    assert optimize._evaluate(request, 600.0, 80.0, 45.0) is None
    point = optimize._evaluate(request, 2000.0, 80.0, 45.0)
    assert point is not None
    assert point.circulating_load_percent <= optimize.MAX_CIRCULATING_LOAD_PERCENT


def test_active_cap_note_when_load_near_limit() -> None:
    cap = optimize.MAX_CIRCULATING_LOAD_PERCENT
    assert optimize.cap_notes(0.5 * cap) == []
    assert any("Restrição ativa" in n for n in optimize.cap_notes(0.97 * cap))
    result = _designed()
    assert result.circulating_load_percent is not None
    # Neste caso o limite é a restrição ativa: o ponto mais barato (922 kW) passa de 400% com
    # a bateria Plitt e o resultado fica num ponto mais caro (~252%), então o aviso aparece.
    assert result.circulating_load_percent < 0.95 * cap
    assert any("Restrição ativa na confirmação" in text for text in result.experimental)
