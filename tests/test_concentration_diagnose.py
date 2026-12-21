"""Poda e diagnóstico do pedido de concentração (CCDS Etapa 2, Task 5)."""

from typing import Any

from coreminer.design.concentration_diagnose import (
    ConcentrationReason,
    check_request,
    concentration_diagnosis,
)
from coreminer.design.concentration_schema import ConcentrationRequest
from coreminer.design.topology.grammar import generate_topologies, rules_from_request
from design_fixtures import itabirito_request

ALL_TECH = ["magnetic", "spiral", "flotation", "deslime", "regrind"]


def _two(
    fe_v: float, sio2_v: float, fe_g: float = 0.0, sio2_g: float = 100.0, **over: Any
) -> ConcentrationRequest:
    species = [
        {"id": "rico", "density_t_m3": 5.0, "fe_percent": fe_v, "sio2_percent": sio2_v},
        {"id": "ganga", "density_t_m3": 2.65, "fe_percent": fe_g, "sio2_percent": sio2_g},
    ]
    return itabirito_request(species=species, **over)


def test_itabirito_default_request_passes() -> None:
    assert check_request(itabirito_request()) == []


def test_fe_above_richest_species_is_rejected_early() -> None:
    msgs = check_request(itabirito_request(min_fe_percent=70.0))
    assert len(msgs) == 1
    assert "69,9" in msgs[0]
    assert "70" in msgs[0]
    assert "hematita" in msgs[0]


def test_sio2_zero_with_quartz_only_gangue_is_ok_but_reported_hard() -> None:
    # Mistura hematita + quartzo: SiO2 <= 0 só com f = 1 (Fe 69,9). Viável, mas no limite.
    assert check_request(itabirito_request(max_sio2_percent=0.0)) == []


def test_fe60_sio2_05_is_feasible_on_mixing_line() -> None:
    # Fe >= 60: f >= 0,8584; SiO2 <= 0,5: f >= 0,995; ambos crescem com f -> f >= 0,995 serve.
    assert check_request(itabirito_request(min_fe_percent=60.0, max_sio2_percent=0.5)) == []


def test_sio2_inconsistent_with_fe_gives_numbers() -> None:
    # Rico: Fe 65 / SiO2 2; ganga Fe 0 / SiO2 100. Fe >= 60 -> f >= 0,9231;
    # SiO2 <= 1,5 -> f >= 1,0051 (>1). Melhor SiO2 com Fe >= 60 é em f = 1: 2,00 %.
    req = _two(65.0, 2.0, min_fe_percent=60.0, max_sio2_percent=1.5)
    msgs = check_request(req)
    assert len(msgs) == 1
    m = msgs[0]
    assert "0,923" in m
    assert "1,005" in m
    assert "2,00" in m
    assert "1,5" in m


def test_species_count_three_rejected_with_limitation() -> None:
    species = [
        {"id": "a", "density_t_m3": 5.0, "fe_percent": 69.9, "sio2_percent": 0},
        {"id": "b", "density_t_m3": 4.0, "fe_percent": 60.0, "sio2_percent": 5},
        {"id": "c", "density_t_m3": 2.65, "fe_percent": 0, "sio2_percent": 100},
    ]
    req = itabirito_request(species=species, feed_solids_tph=[[1.0, 1.0, 1.0]] * 9)
    msgs = check_request(req)
    assert len(msgs) == 1
    assert "2 espécies" in msgs[0]
    assert "limitação" in msgs[0]
    assert "3" in msgs[0]


def test_tie_in_fe_percent_rejected() -> None:
    msgs = check_request(_two(50.0, 0.0, fe_g=50.0, sio2_g=100.0))
    assert len(msgs) == 1
    assert "50" in msgs[0]
    assert "mesmo teor" in msgs[0]


def test_product_p80_below_grid() -> None:
    msgs = check_request(itabirito_request(product_p80_um=30.0))
    assert len(msgs) == 1
    assert "30" in msgs[0]
    assert "45" in msgs[0]
    assert "malha" in msgs[0]


def test_all_technologies_forbidden_gives_no_topology_reason() -> None:
    req = itabirito_request(forbidden_technologies=ALL_TECH)
    assert generate_topologies(rules_from_request(req)) == []
    text = " ".join(
        concentration_diagnosis(
            req, ConcentrationReason.NO_TOPOLOGY, forbidden=ALL_TECH, max_stages=2
        )
    )
    assert "nenhum circuito" in text
    assert "flotation" in text
    assert "proib" in text


def test_zero_flotation_stages_still_yields_circuits() -> None:
    req = itabirito_request(max_flotation_stages=0)
    assert len(generate_topologies(rules_from_request(req))) == 5


def test_check_request_never_mutates_request() -> None:
    for req in (
        itabirito_request(),
        itabirito_request(min_fe_percent=70.0),
        _two(65.0, 2.0, min_fe_percent=60.0, max_sio2_percent=1.5),
        itabirito_request(product_p80_um=30.0),
    ):
        before = req.model_dump()
        check_request(req)
        for r in ConcentrationReason:
            concentration_diagnosis(
                req,
                r,
                best_fe=60.0,
                best_sio2=3.0,
                best_topology_id="t",
                n_evaluated=4,
                evaluated=3,
                total=9,
                allowed=None,
                forbidden=[],
                max_stages=2,
            )
        assert req.model_dump() == before


def test_diagnosis_text_names_the_active_constraint_and_numbers() -> None:
    req: ConcentrationRequest = itabirito_request()
    nf = " ".join(
        concentration_diagnosis(
            req,
            ConcentrationReason.NO_FEASIBLE,
            best_fe=65.2,
            best_sio2=2.7,
            best_topology_id="mag+flot2",
            n_evaluated=12,
        )
    )
    assert "65,2" in nf
    assert "2,7" in nf
    assert "mag+flot2" in nf
    assert "12" in nf
    assert "67" in nf
    assert "1,5" in nf
    assert "relax" in nf
    for reason, key in (
        (ConcentrationReason.TIME_BUDGET, "900"),  # padrões do esquema
        (ConcentrationReason.CANDIDATE_CAP, "60"),
    ):
        t = " ".join(concentration_diagnosis(req, reason, evaluated=7, total=30))
        assert "7" in t
        assert "30" in t
        assert key in t
        assert "não prova" in t


def test_sio2_slope_positive_infeasible_says_f_at_most() -> None:
    # Rico Fe 60/SiO2 10, ganga Fe 0/SiO2 2: Fe >= 50 -> f >= 0,833; SiO2 <= 5 -> f <= 0,375.
    msgs = check_request(_two(60.0, 10.0, sio2_g=2.0, min_fe_percent=50.0, max_sio2_percent=5.0))
    assert len(msgs) == 1
    assert "f ≥ 0,833" in msgs[0]
    assert "f ≤ 0,375" in msgs[0]
    assert "nenhum f" not in msgs[0]


def test_sio2_below_gangue_sio2_says_no_mixture() -> None:
    msgs = check_request(_two(60.0, 10.0, sio2_g=2.0, min_fe_percent=50.0, max_sio2_percent=1.0))
    assert len(msgs) == 1
    assert "nenhuma mistura" in msgs[0]
    assert "2" in msgs[0]


def test_sio2_slope_zero_feasible_and_infeasible() -> None:
    ok = _two(60.0, 3.0, sio2_g=3.0, min_fe_percent=50.0, max_sio2_percent=5.0)
    assert check_request(ok) == []
    bad = _two(60.0, 3.0, sio2_g=3.0, min_fe_percent=50.0, max_sio2_percent=2.0)
    msgs = check_request(bad)
    assert len(msgs) == 1
    assert "nenhuma mistura" in msgs[0]
    assert "3" in msgs[0]


def test_fe_min_below_gangue_fe_clamps_f_to_zero() -> None:
    req = _two(60.0, 10.0, fe_g=10.0, sio2_g=2.0, min_fe_percent=5.0, max_sio2_percent=1.0)
    msgs = check_request(req)
    assert len(msgs) == 1
    assert "f ≥ 0,000" in msgs[0]


def test_product_p80_equal_to_smallest_aperture_passes() -> None:
    assert check_request(itabirito_request(product_p80_um=45.0)) == []


def test_checks_state_mixing_line_hypothesis() -> None:
    inconsistent = check_request(_two(65.0, 2.0, min_fe_percent=60.0, max_sio2_percent=1.5))[0]
    ceiling = check_request(itabirito_request(min_fe_percent=70.0))[0]
    for m in (inconsistent, ceiling):
        assert "reta de mistura" in m
        assert "hipótese, origem D" in m


def test_diagnosis_with_missing_facts_does_not_raise() -> None:
    req = itabirito_request()
    for r in (
        ConcentrationReason.NO_FEASIBLE,
        ConcentrationReason.TIME_BUDGET,
        ConcentrationReason.CANDIDATE_CAP,
        ConcentrationReason.NO_TOPOLOGY,
    ):
        assert concentration_diagnosis(req, r)


def test_time_budget_diagnosis_warns_about_bias_and_non_reproducibility() -> None:
    t = " ".join(
        concentration_diagnosis(
            itabirito_request(), ConcentrationReason.TIME_BUDGET, evaluated=7, total=30
        )
    )
    assert "não é reproduzível" in t  # o conjunto avaliado depende da carga da máquina
    assert "mais simples" in t
    assert "limpadoras" in t
    assert "scavengers" in t
    assert "remoagens" in t
    assert "enviesa" in t
    cap = " ".join(
        concentration_diagnosis(
            itabirito_request(), ConcentrationReason.CANDIDATE_CAP, evaluated=7, total=30
        )
    )
    assert "mais simples" in cap  # o corte por candidatos também deixa de fora os complexos
    assert "não é reproduzível" not in cap  # esse corte é determinístico
