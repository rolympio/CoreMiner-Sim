"""Construtor do Project de cada alternativa de concentração (CCDS Etapa 2, Task 4)."""

import pytest

from coreminer.design.circuit import grinding_project
from coreminer.design.schema import DesignRequest
from coreminer.design.topology import (
    Rules,
    Topology,
    build_candidate_project,
    design_variables,
    generate_topologies,
    product_port,
)
from coreminer.design.topology.build import ENTRY_DILUTION_ID, ENTRY_SOLIDS_PERCENT
from coreminer.equipment import load_equipment_types
from coreminer.project import PortRef, Project, SpeciesSpec, simulate
from coreminer.solver.fixed_point import ConvergenceError
from design_fixtures import itabirito_request

TOPOLOGIES = generate_topologies(Rules())


@pytest.fixture(scope="module")
def grinding() -> Project:
    r = itabirito_request()
    request = DesignRequest(
        apertures_um=r.apertures_um,
        species=r.species,
        feed_solids_tph=r.feed_solids_tph,
        feed_solids_percent=r.feed_solids_percent,
        bond_wi_kwh_t=r.bond_wi_kwh_t,
        target_p80_um=r.product_p80_um,
    )
    # Moinho e corte plausíveis para 500 t/h; a qualidade da moagem não está em teste.
    return grinding_project(request, 6000.0, 100.0, 300.0)


@pytest.fixture(scope="module")
def flows(grinding: Project) -> tuple[float, float]:
    overflow = next(
        s
        for s in simulate(grinding).streams
        if s.source == PortRef(unit="ciclone", port="overflow")
    )
    return overflow.solids_tph, overflow.water_tph


def middle(t: Topology) -> dict[str, float]:
    return {v.name: (v.low + v.high) / 2 for v in design_variables(t)}


def test_built_project_validates_and_simulates_for_every_default_topology(
    grinding: Project, flows: tuple[float, float]
) -> None:
    assert len(TOPOLOGIES) == 47
    converged = 0
    for t in TOPOLOGIES:
        project = build_candidate_project(t, grinding, middle(t), entry_flows=flows)
        Project.model_validate(project.model_dump())
        try:
            simulate(project)
        except (ValueError, ConvergenceError):
            continue
        converged += 1
    print(f"convergiram {converged} de {len(TOPOLOGIES)}")
    assert converged > 0


def test_unit_ids_unique_and_stable(grinding: Project, flows: tuple[float, float]) -> None:
    for t in TOPOLOGIES:
        a = build_candidate_project(t, grinding, middle(t), entry_flows=flows)
        b = build_candidate_project(t, grinding, middle(t), entry_flows=flows)
        ids = [u.id for u in a.units]
        assert len(ids) == len(set(ids))
        assert a == b


def test_design_variable_bounds_are_ordered_and_documented_as_origin_D() -> None:
    for t in TOPOLOGIES:
        variables = design_variables(t)
        names = [v.name for v in variables]
        assert len(names) == len(set(names))
        for v in variables:
            assert v.low < v.high
            assert v.origin == "D"
            assert v.name == f"{v.node_id}.{v.param}"
            assert v.node_id in {n.id for n in t.nodes}


def test_values_outside_bounds_are_rejected(grinding: Project, flows: tuple[float, float]) -> None:
    t = next(t for t in TOPOLOGIES if any(n.id == "rougher" for n in t.nodes))
    v = design_variables(t)[0]
    with pytest.raises(ValueError, match="fora da faixa"):
        build_candidate_project(t, grinding, {v.name: v.high * 10}, entry_flows=flows)


def test_unknown_variable_is_rejected(grinding: Project, flows: tuple[float, float]) -> None:
    t = TOPOLOGIES[0]
    with pytest.raises(ValueError, match="desconhecida"):
        build_candidate_project(t, grinding, {"nada.x": 1.0}, entry_flows=flows)


def test_grinding_units_are_preserved_byte_for_byte(
    grinding: Project, flows: tuple[float, float]
) -> None:
    for t in TOPOLOGIES:
        project = build_candidate_project(t, grinding, middle(t), entry_flows=flows)
        built = {u.id: u.model_dump() for u in project.units}
        for unit in grinding.units:
            assert built[unit.id] == unit.model_dump()
        for item in (*grinding.connections, *grinding.feeds):
            assert item in (*project.connections, *project.feeds)
        assert project.species == grinding.species
        assert project.apertures_um == grinding.apertures_um


def test_round_trip_json(grinding: Project, flows: tuple[float, float]) -> None:
    t = TOPOLOGIES[-1]
    project = build_candidate_project(t, grinding, middle(t), entry_flows=flows)
    assert Project.model_validate_json(project.model_dump_json()) == project


def test_entry_dilution_adds_water_but_never_negative(
    grinding: Project, flows: tuple[float, float]
) -> None:
    t = next(t for t in TOPOLOGIES if t.description.startswith("Flotação"))

    def water(entry: tuple[float, float]) -> float:
        project = build_candidate_project(t, grinding, middle(t), entry_flows=entry)
        return next(f.water_tph for f in project.feeds if f.target.unit == ENTRY_DILUTION_ID)

    solids, _ = flows
    target = ENTRY_SOLIDS_PERCENT["flotation"]
    dense = solids * (100 - 60) / 60  # 60 % de sólidos: precisa de água
    assert water((solids, dense)) == pytest.approx(solids * (100 - target) / target - dense)
    assert water((solids, solids * 10)) == 0.0  # já diluída: não acrescenta nada
    # Sem `entry_flows` o construtor simula a moagem e chega ao mesmo valor.
    assert water(flows) == pytest.approx(
        next(
            f.water_tph
            for f in build_candidate_project(t, grinding, middle(t)).feeds
            if f.target.unit == ENTRY_DILUTION_ID
        )
    )


def test_product_port_exists_in_built_project(
    grinding: Project, flows: tuple[float, float]
) -> None:
    for t in TOPOLOGIES:
        project = build_candidate_project(t, grinding, middle(t), entry_flows=flows)
        port = product_port(t)
        types = {u.id: u.type for u in project.units}
        assert port.port in load_equipment_types()[types[port.unit]].outputs
        assert not any(c.source == port for c in project.connections)


def _with_species(project: Project, species: list[SpeciesSpec], columns: list[int]) -> Project:
    """Mesmo projeto com outra lista de espécies; `columns` escolhe as colunas das alimentações
    (-1 = coluna nova com zero)."""
    feeds = [
        f.model_copy(
            update={
                "solids_tph": [[row[c] if c >= 0 else 0.0 for c in columns] for row in f.solids_tph]
            }
        )
        for f in project.feeds
    ]
    return project.model_copy(update={"species": species, "feeds": feeds})


@pytest.mark.parametrize("description", ["Flotação reversa", "Separação magnética"])
def test_species_order_does_not_change_the_result(grinding: Project, description: str) -> None:
    t = next(t for t in TOPOLOGIES if t.description.startswith(description))
    swapped = _with_species(grinding, grinding.species[::-1], [1, 0])
    results = []
    for g in (grinding, swapped):
        port = product_port(t)
        streams = simulate(build_candidate_project(t, g, middle(t))).streams
        product = next(s for s in streams if s.source == port)
        results.append((product.solids_tph, product.fe_percent, product.sio2_percent))
    # Diferença só da tolerância do solver de reciclo (ordem de cálculo diferente).
    assert results[1] == pytest.approx(results[0], rel=1e-6)


def test_three_species_are_rejected_at_build_time(grinding: Project) -> None:
    extra = SpeciesSpec(id="magnetita", density_t_m3=5.1, fe_percent=72.4, sio2_percent=0)
    project = _with_species(grinding, [*grinding.species, extra], [0, 1, -1])
    with pytest.raises(ValueError, match="exatamente 2 espécies"):
        build_candidate_project(TOPOLOGIES[0], project, {}, entry_flows=(1.0, 1.0))


def test_equal_fe_percent_is_rejected(grinding: Project) -> None:
    species = [s.model_copy(update={"fe_percent": 30.0}) for s in grinding.species]
    with pytest.raises(ValueError, match="mesmo teor de Fe"):
        build_candidate_project(
            TOPOLOGIES[0],
            grinding.model_copy(update={"species": species}),
            {},
            entry_flows=(1.0, 1.0),
        )
