"""Gramática de topologias de concentração (CCDS Etapa 2, Task 3)."""

import dataclasses

import pytest

from coreminer.design.topology import (
    BLOCKS,
    FEED,
    BlockRole,
    Edge,
    Node,
    Rules,
    Topology,
    generate_topologies,
    rules_description,
    rules_from_request,
    validate_topology,
)
from coreminer.design.topology.grammar import topology_id
from design_fixtures import itabirito_request

FLOTATION = {BlockRole.ROUGHER, BlockRole.CLEANER, BlockRole.SCAVENGER}


def _roles(t: Topology) -> set[BlockRole]:
    return {n.role for n in t.nodes}


def _hand_built(edges: tuple[Edge, ...], nodes: tuple[Node, ...] | None = None) -> Topology:
    nodes = nodes or (Node("rougher", BlockRole.ROUGHER), Node("cleaner1", BlockRole.CLEANER))
    return Topology(
        id="manual",
        nodes=nodes,
        edges=edges,
        product=("cleaner1", "conc"),
        description="manual",
    )


def test_enumeration_is_deterministic_and_deduplicated() -> None:
    first = generate_topologies(Rules())
    second = generate_topologies(Rules())
    assert first == second
    ids = [t.id for t in first]
    assert len(ids) == len(set(ids))
    assert all(len(i) == 8 and int(i, 16) >= 0 for i in ids)
    # O id é o hash da estrutura: recalcular dá o mesmo valor, e mudar a descrição não muda.
    for t in first:
        assert topology_id(t.nodes, t.edges, t.product) == t.id
        assert topology_id(t.nodes, t.edges, t.product) == topology_id(
            dataclasses.replace(t, description="outra").nodes, t.edges, t.product
        )
    assert len({(t.nodes, t.edges, t.product) for t in first}) == len(first)


def test_every_generated_topology_is_valid() -> None:
    for rules in (Rules(), Rules(max_flotation_stages=3, max_scavengers=2, max_regrinds=2)):
        for t in generate_topologies(rules):
            assert validate_topology(t) == [], (t.description, validate_topology(t))
            assert BlockRole.THICKEN not in _roles(t)


def test_default_rules_give_at_least_eight_topologies() -> None:
    topologies = generate_topologies(Rules())
    assert 8 <= len(topologies) <= 120
    assert len(topologies) == 47
    # Ordem canônica: os mais simples primeiro.
    sizes = [sum(n.role is not BlockRole.MIXER for n in t.nodes) for t in topologies]
    assert sizes == sorted(sizes)
    assert sizes[0] == 1


def test_no_undeclared_cycles() -> None:
    declared = {
        (BlockRole.CLEANER, "tail"),
        (BlockRole.SCAVENGER, "conc"),
        (BlockRole.REGRIND, "product"),
    }
    seen: set[tuple[BlockRole, str]] = set()
    for t in generate_topologies(Rules(max_flotation_stages=3, max_scavengers=2, max_regrinds=2)):
        roles = {n.id: n.role for n in t.nodes}
        for e in t.edges:
            if e.recycle:
                seen.add((roles[e.src], e.src_side))
        assert {(roles[e.src], e.src_side) for e in t.edges if e.recycle} <= declared
    assert seen == declared
    # Um ciclo sem aresta marcada como reciclo é rejeitado.
    loop = _hand_built(
        (
            Edge(FEED, "product", "mix", "first"),
            Edge("mix", "product", "rougher"),
            Edge("rougher", "conc", "cleaner1"),
            Edge("cleaner1", "tail", "mix", "second"),
        ),
        (
            Node("mix", BlockRole.MIXER),
            Node("rougher", BlockRole.ROUGHER),
            Node("cleaner1", BlockRole.CLEANER),
        ),
    )
    assert any("ciclo" in e for e in validate_topology(loop))
    declared_loop = dataclasses.replace(
        loop, edges=(*loop.edges[:3], dataclasses.replace(loop.edges[3], recycle=True))
    )
    assert validate_topology(declared_loop) == []
    # Reciclo marcado em corrente não declarada (rejeito do rougher) é erro.
    wrong = _hand_built(
        (
            Edge(FEED, "product", "mix", "first"),
            Edge("mix", "product", "rougher"),
            Edge("rougher", "conc", "cleaner1"),
            Edge("rougher", "tail", "mix", "second", recycle=True),
        ),
        loop.nodes,
    )
    assert any("reciclo não declarado" in e.lower() for e in validate_topology(wrong))


def test_forbidden_technology_is_filtered() -> None:
    every = generate_topologies(Rules())
    assert any(BlockRole.MAGNETIC in _roles(t) for t in every)
    kept = generate_topologies(Rules(forbidden=frozenset({"magnetic"})))
    assert kept
    assert all(BlockRole.MAGNETIC not in _roles(t) for t in kept)
    assert {t.id for t in kept} == {t.id for t in every if BlockRole.MAGNETIC not in _roles(t)}
    no_magnet = generate_topologies(Rules(magnetic_possible=False))
    assert {t.id for t in no_magnet} == {t.id for t in kept}


def test_required_technology_only() -> None:
    only = generate_topologies(Rules(allowed=frozenset({"flotation"})))
    assert only
    assert all(_roles(t) - {BlockRole.MIXER} <= FLOTATION for t in only)
    # 1 rougher × (0..1 cleaner) × (0..1 scavenger) = 4 circuitos.
    assert len(only) == 4
    with_regrind = generate_topologies(Rules(allowed=frozenset({"flotation", "regrind"})))
    assert len(with_regrind) == 7
    assert generate_topologies(Rules(allowed=frozenset())) == []


def test_zero_stage_limits_give_empty_list_not_error() -> None:
    assert (
        generate_topologies(Rules(max_flotation_stages=0, allowed=frozenset({"flotation"}))) == []
    )
    assert (
        generate_topologies(
            Rules(max_flotation_stages=0, allowed=frozenset({"flotation", "regrind"}))
        )
        == []
    )
    # Sem flotação ainda sobram deslamagem e pré-concentração (3 × 2 − 1 = 5).
    no_flot = generate_topologies(Rules(max_flotation_stages=0))
    assert len(no_flot) == 5
    assert all(not (_roles(t) & FLOTATION) for t in no_flot)


def test_validate_detects_dangling_port_and_multiple_inputs() -> None:
    good = _hand_built(
        (Edge(FEED, "product", "rougher"), Edge("rougher", "conc", "cleaner1")),
    )
    assert validate_topology(good) == []
    # Rejeito do rougher e do cleaner sem destino são rejeitos finais válidos.
    assert set(good.rejects) == {("rougher", "tail"), ("cleaner1", "tail")}

    dangling = _hand_built((Edge(FEED, "product", "rougher"),))
    assert any("cleaner1" in e and "não recebe" in e for e in validate_topology(dangling))

    double = _hand_built(
        (
            Edge(FEED, "product", "rougher"),
            Edge("rougher", "conc", "cleaner1"),
            Edge("rougher", "tail", "cleaner1"),
        )
    )
    assert any("mais de uma" in e for e in validate_topology(double))

    ghost = _hand_built(
        (
            Edge(FEED, "product", "rougher"),
            Edge("rougher", "conc", "cleaner1"),
            Edge("cleaner1", "tail", "fantasma"),
        )
    )
    assert any("fantasma" in e for e in validate_topology(ghost))

    bad_side = _hand_built(
        (Edge(FEED, "product", "rougher"), Edge("rougher", "middlings", "cleaner1"))
    )
    assert any("middlings" in e for e in validate_topology(bad_side))

    product_out = dataclasses.replace(
        good, edges=(*good.edges, Edge("cleaner1", "conc", "rougher", recycle=True))
    )
    assert validate_topology(product_out)


def test_reverse_flotation_iron_leaves_by_tails() -> None:
    assert BLOCKS[BlockRole.ROUGHER].ports["conc"] == "tails"
    assert BLOCKS[BlockRole.ROUGHER].ports["tail"] == "froth"
    for role in FLOTATION:
        assert BLOCKS[role].equipment_type == "concentration.flotation"
        assert BLOCKS[role].ports == {"conc": "tails", "tail": "froth"}
    only = generate_topologies(Rules(allowed=frozenset({"flotation"})))
    simplest = only[0]
    assert [n.role for n in simplest.nodes] == [BlockRole.ROUGHER]
    _node, side = simplest.product
    assert side == "conc"
    assert BLOCKS[BlockRole.ROUGHER].ports[side] == "tails"


def test_block_specs_carry_origin_d_design_variables() -> None:
    assert BLOCKS[BlockRole.MAGNETIC].ports == {"conc": "concentrate", "tail": "tailings"}
    assert BLOCKS[BlockRole.SPIRAL].ports["middlings"] == "middlings"
    assert BLOCKS[BlockRole.DESLIME].ports == {"conc": "underflow", "tail": "overflow"}
    assert BLOCKS[BlockRole.REGRIND].ports == {"product": "overflow"}
    assert BLOCKS[BlockRole.MIXER].inputs == ("first", "second")
    for spec in BLOCKS.values():
        for v in spec.variables:
            assert v.origin == "D"
            assert v.low < v.high
            assert v.note
    names = {(r, v.param) for r, s in BLOCKS.items() for v in s.variables}
    assert (BlockRole.REGRIND, "power_kw") in names
    assert (BlockRole.REGRIND, "d50c_um") in names
    regrind_units = {v.param: v.equipment_type for v in BLOCKS[BlockRole.REGRIND].variables}
    assert regrind_units == {
        "power_kw": "grinding.ball_mill_hf",
        "d50c_um": "grinding.partition_cyclone",
    }


def test_rules_from_request_and_description() -> None:
    rules = rules_from_request(
        itabirito_request(
            allowed_technologies=["flotation"],
            forbidden_technologies=["magnetic"],
            max_flotation_stages=3,
        )
    )
    assert rules.allowed == frozenset({"flotation"})
    assert rules.forbidden == frozenset({"magnetic"})
    assert rules.max_flotation_stages == 3
    assert rules.magnetic_possible is True
    assert rules_from_request(itabirito_request()).allowed is None
    text = rules_description()
    assert len(text) >= 5
    assert all(isinstance(s, str) and s for s in text)
    joined = " ".join(text)
    assert "origem D" in joined
    assert "tails" in joined


def test_rules_reject_limits_above_ceiling() -> None:
    with pytest.raises(ValueError, match="teto"):
        Rules(max_flotation_stages=9)


def test_rule_text_is_honest_about_fixed_magnetic_option() -> None:
    text = " ".join(rules_description())
    assert "sempre permite o tambor magnético" in text
    assert "não é refinado" in text
    assert "só entra quando alguma espécie" not in text
