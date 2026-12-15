import dataclasses
from functools import cache
from typing import Any

import pytest
from pydantic import ValidationError

import coreminer.design.optimize as optimize
from coreminer.design.circuit import build_grinding_project
from coreminer.design.completeness import completeness_report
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
    assert optimize.cap_notes(0.5 * cap, cap, "hipótese, origem D") == []
    assert any(
        "Restrição ativa" in n for n in optimize.cap_notes(0.97 * cap, cap, "hipótese, origem D")
    )
    result = _designed()
    assert result.circulating_load_percent is not None
    # Neste caso o limite é a restrição ativa: o ponto mais barato (922 kW) passa de 400% com
    # a bateria Plitt e o resultado fica num ponto mais caro (~252%), então o aviso aparece.
    assert result.circulating_load_percent < 0.95 * cap
    assert any("Restrição ativa na confirmação" in text for text in result.experimental)


def _is_battery(project: Project) -> bool:
    return any(u.type == "classification.cyclone_battery" for u in project.units)


def test_confirmation_stops_at_simulation_cap(monkeypatch: pytest.MonkeyPatch) -> None:
    # Toda simulação com a bateria Plitt falha: sem limite, a varredura de confirmação tenta
    # cada candidato e cada % de sólidos; com limite 3, para na terceira simulação.
    calls = {"battery": 0}

    def battery_fails(project: Project) -> SimulationResult:
        if _is_battery(project):
            calls["battery"] += 1
            raise ConvergenceError("falha da bateria (teste)")
        return simulate(project)

    monkeypatch.setattr(optimize, "simulate", battery_fails)
    result = design_grinding(_request(), **FAST)
    assert result.status == "infeasible"
    assert calls["battery"] > 3
    calls["battery"] = 0
    result = design_grinding(_request(max_confirm_simulations=3), **FAST)
    assert calls["battery"] == 3
    assert result.status == "infeasible"
    assert "limite de 3 simulações" in result.diagnosis[0]
    assert result.search["confirm_simulations"] == 3


def test_reports_final_cyclone_feed_solids_percent() -> None:
    result = _designed()
    feed = _stream(simulate(_project(result)), "caixa", "product")
    assert feed.solids_percent is not None
    assert result.cyclone_feed_solids_percent == pytest.approx(feed.solids_percent)


def test_cap_note_only_when_every_percent_failed(monkeypatch: pytest.MonkeyPatch) -> None:
    # A semente 1 confirma o primeiro candidato no segundo % de sólidos (60%). A primeira
    # tentativa vira falha por carga circulante: a mesma potência passa no % seguinte, então
    # nenhum ponto foi descartado pelo limite e não há nota de restrição ativa.
    real = optimize._confirm
    first: list[tuple[Any, ...]] = []

    def cap_then_ok(request: DesignRequest, *args: Any, **kwargs: Any) -> Any:
        if not first:
            first.append(args)
            return f"com a bateria Plitt, carga circulante 450% {optimize.CAP_EXCEEDED}"
        return real(request, *args, **kwargs)

    monkeypatch.setattr(optimize, "_confirm", cap_then_ok)
    result = design_grinding(_request(seed=1), **FAST)
    assert result.status == "ok", result.diagnosis
    assert result.mill is not None
    assert result.mill.absorbed_power_kw == pytest.approx(first[0][0])
    assert not any("Restrição ativa na confirmação" in text for text in result.experimental)


def test_cheapest_candidate_confirmed_first(monkeypatch: pytest.MonkeyPatch) -> None:
    # O refino pode devolver potência maior que a do melhor ponto da busca; a confirmação
    # começa pela menor potência mesmo assim.
    powers: list[float] = []
    refined: list[float] = []

    def costly_refine(request: DesignRequest, best: Any, bounds: Any) -> Any:
        refined.append(1.2 * best.power_kw)
        return dataclasses.replace(best, power_kw=refined[0])

    def spy(request: DesignRequest, power: float, *args: Any, **kwargs: Any) -> str:
        powers.append(power)
        return "falha (teste)"

    monkeypatch.setattr(optimize, "_refine", costly_refine)
    monkeypatch.setattr(optimize, "_confirm", spy)
    design_grinding(_request(), **FAST)
    assert powers[0] < refined[0]


def test_circulating_load_limit_is_configurable() -> None:
    # Corte 80 µm a 2000 kW dá ~350% de carga circulante: cai com limite 300, passa com 600.
    rejected: list[str] = []
    low = _request(max_circulating_load_percent=300.0)
    assert optimize._evaluate(low, 2000.0, 80.0, 45.0, rejected) is None
    assert "limite de carga circulante de 300% (definido pelo usuário)" in rejected[0]
    high = _request(max_circulating_load_percent=600.0)
    point = optimize._evaluate(high, 2000.0, 80.0, 45.0)
    assert point is not None
    assert 300.0 < point.circulating_load_percent <= 600.0
    # Padrão: a mensagem traz o limite padrão como hipótese de origem D (1500 kW, ~540%).
    rejected.clear()
    assert optimize._evaluate(_request(), 1500.0, 80.0, 45.0, rejected) is None
    limit = optimize.MAX_CIRCULATING_LOAD_PERCENT
    assert f"limite de carga circulante de {limit:.0f}% (hipótese, origem D)" in rejected[0]


def test_active_cap_note_prints_configured_limit() -> None:
    notes = optimize.cap_notes(580.0, 600.0, "definido pelo usuário")
    assert any("no limite de 600% (definido pelo usuário)" in n for n in notes)
    assert optimize.cap_notes(500.0, 600.0, "definido pelo usuário") == []


def test_diagnosis_prints_configured_limit() -> None:
    result = design_grinding(
        _request(p80_tolerance=1e-5, max_circulating_load_percent=600.0), **FAST
    )
    assert result.status == "infeasible"
    text = " ".join(result.diagnosis)
    assert "até 600% (definido pelo usuário)" in text
    assert "carga circulante acima de 600%" in text
    assert "400%" not in text


@pytest.mark.parametrize("value", [0.0, -10.0, 2000.1])
def test_circulating_load_limit_validation(value: float) -> None:
    with pytest.raises(ValidationError):
        _request(max_circulating_load_percent=value)


def test_circulating_load_limit_origin_in_assumptions() -> None:
    _, default = completeness_report(_request())
    limit = optimize.MAX_CIRCULATING_LOAD_PERCENT
    assert any(f"Carga circulante máxima {limit:.0f}% (hipótese, origem D)" in a for a in default)
    _, custom = completeness_report(_request(max_circulating_load_percent=600.0))
    line = next(a for a in custom if "Carga circulante máxima" in a)
    assert "600%" in line
    assert "definido pelo usuário" in line
    assert "origem D" not in line
    assert _request(max_circulating_load_percent=2000.0).max_circulating_load_percent == 2000.0


def test_power_range_does_not_depend_on_wi() -> None:
    # A energia do modelo HF não depende do Wi: minério mole (Wi 5) e o caso padrão (Wi 12)
    # têm a mesma faixa de potência e o mesmo projeto.
    soft = design_grinding(_request(bond_wi_kwh_t=Sourced(value=5.0, origin="D")), **FAST)
    hard = _designed()
    assert soft.status == "ok", soft.diagnosis
    assert soft.search["bounds"]["power_kw"] == hard.search["bounds"]["power_kw"]
    assert soft.specific_energy_kwh_t == pytest.approx(hard.specific_energy_kwh_t)


def test_power_range_is_disclosed_as_hypothesis() -> None:
    low, high = optimize.SPECIFIC_ENERGY_RANGE_KWH_T
    note = f"Faixa de potência da busca: {low:g} a {high:g} kWh/t"
    assert any(note in text and "origem D" in text for text in _designed().experimental)
    assert not any(
        note in text for text in optimize.experimental_notes(_request(max_mill_power_kw=900.0))
    )


def test_internal_power_ceiling_gets_its_own_reason(monkeypatch: pytest.MonkeyPatch) -> None:
    # Teto baixo (5 kWh/t, metade do que o caso precisa): o melhor ponto fica no teto e o
    # diagnóstico culpa a faixa da busca, não a tolerância de P80.
    monkeypatch.setattr(optimize, "SPECIFIC_ENERGY_RANGE_KWH_T", (0.5, 5.0))
    result = design_grinding(_request(), **FAST)
    assert result.status == "infeasible"
    text = " ".join(result.diagnosis)
    assert "faixa de potência da busca" in text
    assert "origem D" in text
    assert "max_mill_power_kw" in text
    assert "aumentar a tolerância de P80" not in text


def _scaled(factor: float, **changes: Any) -> DesignRequest:
    feed = [[factor * v for v in row] for row in _request().feed_solids_tph]
    return _request(feed_solids_tph=feed, **changes)


def test_residual_tolerance_relative_to_feed_with_floor() -> None:
    # 100 t/h de sólidos a 70%: 142,9 t/h de polpa. O piso de 1e-6 t/h vale nas plantas pequenas.
    pulp = 100.0 / 0.7
    rel = optimize.RESIDUAL_RELATIVE
    assert optimize.max_residual_tph(_request()) == pytest.approx(max(1e-6, rel * pulp))
    assert optimize.max_residual_tph(_scaled(100.0)) == pytest.approx(rel * 100 * pulp)
    assert optimize.max_residual_tph(_scaled(1e-3)) == optimize.MIN_GLOBAL_RESIDUAL_TPH


def test_large_plant_not_blamed_on_cyclones() -> None:
    # Alimentação 100 vezes maior (10000 t/h): com tolerância absoluta, a maior parte dos
    # pontos caía pelo resíduo de massa e o diagnóstico culpava os ciclones.
    result = design_grinding(_scaled(100.0), **FAST)
    assert result.status == "ok", result.diagnosis
    assert result.specific_energy_kwh_t is not None
    assert result.bond_check_kwh_t is not None
    assert 0.5 <= result.specific_energy_kwh_t / result.bond_check_kwh_t <= 2.0
    assert result.mill is not None
    assert result.mill.n_mills > 1
    assert any("moinho HF equivalente" in text for text in result.experimental)


def test_residual_rejections_counted_and_diagnosed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(optimize, "max_residual_tph", lambda request: 0.0)
    result = design_grinding(_request(), **FAST)
    assert result.status == "infeasible"
    text = " ".join(result.diagnosis)
    assert "resíduo global de massa" in result.diagnosis[0]
    assert "por resíduo de massa" in text
    assert "hidrociclones" not in text


def test_ok_result_says_energy_is_best_found_not_global_minimum() -> None:
    assert any("não um mínimo global provado" in text for text in _designed().experimental)


def test_several_mills_note_explains_single_equivalent_unit() -> None:
    assert optimize.mill_notes(1) == []
    note = " ".join(optimize.mill_notes(13))
    assert "13 moinhos" in note
    assert "um único moinho HF equivalente" in note


@pytest.mark.parametrize(
    "changes",
    [
        {"bond_wi_kwh_t": Sourced(value=1e308, origin="D")},
        {"feed_solids_tph": [[1e308], [1e308], [20.0], [15.0], [12.0], [8.0]]},
        {"seed": -1},
    ],
)
def test_extreme_inputs_rejected_by_validation(changes: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        _request(**changes)
