"""Monta o Project de uma alternativa: moagem da Etapa 1 + blocos da topologia.

Hipóteses, origem D:
- Uma só diluição na entrada (`entrada_diluicao`): água acrescentada ao overflow da moagem
  para chegar à % de sólidos alvo da tecnologia do primeiro bloco. Só se acrescenta água
  (nunca se retira); se a corrente já é mais diluída, a água é zero.
- Depois da entrada, cada bloco recebe a água que os modelos lhe dão (limitação: sem
  diluição nem espessamento entre estágios).
- A remoagem (`REGRIND`) vira três unidades: misturador → moinho HF → ciclone de partição,
  com o underflow de volta ao misturador; só o overflow do ciclone sai do bloco.
"""

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal

from coreminer.design.topology.blocks import BLOCKS, FEED, TECHNOLOGY, BlockRole, Topology
from coreminer.design.topology.grammar import validate_topology
from coreminer.equipment import load_equipment_types
from coreminer.project import (
    ConnectionSpec,
    FeedSpec,
    PortRef,
    Position,
    Project,
    UnitSpec,
    simulate,
)

ENTRY_DILUTION_ID = "entrada_diluicao"
# % de sólidos em massa na alimentação de cada tecnologia. Hipótese, origem D: valores
# típicos de operação, sem dado de planta.
ENTRY_SOLIDS_PERCENT: dict[str, float] = {
    "flotation": 40.0,
    "spiral": 35.0,
    "magnetic": 30.0,
    "deslime": 30.0,
}

# Constantes cinéticas da flotação reversa (1/min), hipótese, origem D: as mesmas do
# exemplo de minério de ferro (`iron_ore_project` em coreminer/example.py, hematita 0,002 e
# quartzo 0,14). A ganga flota; a espécie de Fe é deprimida.
FLOTATION_RATE_VALUABLE_PER_MIN = 0.002
FLOTATION_RATE_GANGUE_PER_MIN = 0.14

# Sufixos das unidades internas da remoagem (misturador, moinho, ciclone).
_REGRIND_PARTS = ("_misturador", "_moinho", "_ciclone")


@dataclass(frozen=True)
class NodeVariable:
    """Variável de projeto de um nó: nome estável `"<nó>.<parâmetro>"`."""

    name: str
    node_id: str
    param: str
    equipment_type: str
    low: float
    high: float
    integer: bool = False
    note: str = ""
    origin: Literal["D"] = "D"


def design_variables(t: Topology) -> list[NodeVariable]:
    return [
        NodeVariable(
            f"{n.id}.{v.param}",
            n.id,
            v.param,
            v.equipment_type,
            v.low,
            v.high,
            v.integer,
            v.note,
        )
        for n in t.nodes
        for v in BLOCKS[n.role].variables
    ]


def _roles(t: Topology) -> dict[str, BlockRole]:
    return {n.id: n.role for n in t.nodes}


def _out(roles: Mapping[str, BlockRole], node: str, side: str) -> PortRef:
    port = BLOCKS[roles[node]].ports[side]
    unit = node + "_ciclone" if roles[node] is BlockRole.REGRIND else node
    return PortRef(unit=unit, port=port)


def _in(roles: Mapping[str, BlockRole], node: str, port: str) -> PortRef:
    if roles[node] is BlockRole.REGRIND:
        return PortRef(unit=node + "_misturador", port="first")
    return PortRef(unit=node, port=port)


def product_port(t: Topology) -> PortRef:
    return _out(_roles(t), *t.product)


def _entry_technology(t: Topology) -> str:
    """Tecnologia do primeiro bloco depois da moagem (atravessa misturadores)."""
    roles = _roles(t)
    node = next(e.dst for e in t.edges if e.src == FEED)
    while roles[node] is BlockRole.MIXER:
        node = next(e.dst for e in t.edges if e.src == node)
    return TECHNOLOGY[roles[node]]


def _overflow_flows(grinding: Project, overflow: PortRef) -> tuple[float, float]:
    stream = next(s for s in simulate(grinding).streams if s.source == overflow)
    return stream.solids_tph, stream.water_tph


def _valuable_index(project: Project) -> int:
    """Índice da espécie de Fe (maior `fe_percent`); a outra é a ganga.

    Nesta etapa a síntese trata exatamente 2 espécies: os parâmetros por espécie da
    flotação e da separação magnética são preenchidos a partir dessa distinção.
    """
    species = project.species
    if len(species) != 2:
        raise ValueError(
            f"A síntese de concentração exige exatamente 2 espécies (Fe e ganga); "
            f"o projeto tem {len(species)}"
        )
    fe = [s.fe_percent for s in species]
    if fe[0] is None or fe[1] is None:
        raise ValueError("Informe o fe_percent das 2 espécies")
    if fe[0] == fe[1]:
        raise ValueError("As 2 espécies têm o mesmo teor de Fe: não há espécie de Fe a concentrar")
    return 0 if fe[0] > fe[1] else 1


def _by_species(valuable: int, value: float, gangue: float) -> list[float]:
    return [value, gangue] if valuable == 0 else [gangue, value]


def _params(
    t: Topology, values: Mapping[str, float], n_classes: int, valuable: int
) -> dict[str, dict[str, Any]]:
    """Parâmetros por unidade: os de exemplo, sobrescritos pelas variáveis de projeto."""
    variables = {v.name: v for v in design_variables(t)}
    unknown = sorted(set(values) - set(variables))
    if unknown:
        raise ValueError(f"Variável de projeto desconhecida: {', '.join(unknown)}")
    types = load_equipment_types()
    params: dict[str, dict[str, Any]] = {}
    for n in t.nodes:
        spec = BLOCKS[n.role]
        if n.role is BlockRole.REGRIND:
            for suffix, kind in zip(_REGRIND_PARTS, spec.inner_types, strict=True):
                params[n.id + suffix] = types[kind].example_params(n_classes)
        else:
            params[n.id] = types[spec.equipment_type].example_params(n_classes)
        # Os exemplos supõem [hematita, quartzo]; aqui a ordem vem das espécies do projeto.
        if spec.equipment_type == "concentration.flotation":
            params[n.id]["rate_per_min"] = _by_species(
                valuable, FLOTATION_RATE_VALUABLE_PER_MIN, FLOTATION_RATE_GANGUE_PER_MIN
            )
        elif spec.equipment_type == "concentration.wet_drum_magnetic":
            params[n.id]["magnetic_grade_by_species"] = _by_species(valuable, 1.0, 0.0)
    for name, value in values.items():
        v = variables[name]
        if not (math.isfinite(value) and v.low <= value <= v.high):
            raise ValueError(
                f"{name}: valor {value} fora da faixa [{v.low}, {v.high}] (hipótese, origem D)"
            )
        unit = v.node_id
        if _roles(t)[v.node_id] is BlockRole.REGRIND:
            inner = BLOCKS[BlockRole.REGRIND].inner_types
            unit += _REGRIND_PARTS[inner.index(v.equipment_type)]
        params[unit][v.param] = round(value) if v.integer else value
    return params


def build_candidate_project(
    t: Topology,
    grinding: Project,
    values: Mapping[str, float],
    *,
    grinding_overflow: PortRef = PortRef(unit="ciclone", port="overflow"),  # noqa: B008
    entry_flows: tuple[float, float] | None = None,
) -> Project:
    """Projeto único: moagem intacta + diluição de entrada + blocos da topologia.

    `values` traz as variáveis de projeto (`design_variables`); as ausentes ficam com o
    valor de exemplo do equipamento. `entry_flows` = (sólidos, água) em t/h do overflow da
    moagem; sem ele, a moagem é simulada uma vez para obtê-lo.
    """
    valuable = _valuable_index(grinding)
    errors = validate_topology(t)
    if errors:
        raise ValueError("Topologia inválida: " + "; ".join(errors))
    n_classes = len(grinding.apertures_um) + 1
    params = _params(t, values, n_classes, valuable)
    roles = _roles(t)

    units: list[UnitSpec] = [
        UnitSpec(id=ENTRY_DILUTION_ID, type="core.mixer", position=Position(x=1000, y=120))
    ]
    links: list[tuple[PortRef, PortRef]] = [
        (grinding_overflow, PortRef(unit=ENTRY_DILUTION_ID, port="first"))
    ]
    for i, n in enumerate(t.nodes):
        x = 1240 + 240 * i
        if n.role is BlockRole.REGRIND:
            kinds = BLOCKS[n.role].inner_types
            ids = [n.id + s for s in _REGRIND_PARTS]
            units += [
                UnitSpec(
                    id=uid, type=kind, params=params[uid], position=Position(x=x + 80 * k, y=560)
                )
                for k, (uid, kind) in enumerate(zip(ids, kinds, strict=True))
            ]
            mixer, mill, cyclone = ids
            links += [
                (PortRef(unit=mixer, port="product"), PortRef(unit=mill, port="feed")),
                (PortRef(unit=mill, port="product"), PortRef(unit=cyclone, port="feed")),
                (PortRef(unit=cyclone, port="underflow"), PortRef(unit=mixer, port="second")),
            ]
        else:
            y = 330 if n.role is BlockRole.MIXER else 120
            units.append(
                UnitSpec(
                    id=n.id,
                    type=BLOCKS[n.role].equipment_type,
                    params=params.get(n.id, {}),
                    position=Position(x=x, y=y),
                )
            )
    for e in t.edges:
        src = (
            PortRef(unit=ENTRY_DILUTION_ID, port="product")
            if e.src == FEED
            else _out(roles, e.src, e.src_side)
        )
        links.append((src, _in(roles, e.dst, e.dst_port)))

    clash = {u.id for u in units} & {u.id for u in grinding.units}
    if clash:
        raise ValueError(f"Ids de unidade repetidos entre moagem e concentração: {sorted(clash)}")

    solids, water = entry_flows or _overflow_flows(grinding, grinding_overflow)
    target = ENTRY_SOLIDS_PERCENT[_entry_technology(t)]
    added = max(0.0, solids * (100 - target) / target - water)
    n_species = len(grinding.species)
    return Project(
        **dict(grinding)
        | {
            "name": f"Alternativa {t.id}: {t.description}",
            "units": [*grinding.units, *units],
            "connections": [
                *grinding.connections,
                *(ConnectionSpec(source=a, target=b) for a, b in links),
            ],
            "feeds": [
                *grinding.feeds,
                FeedSpec(
                    target=PortRef(unit=ENTRY_DILUTION_ID, port="second"),
                    solids_tph=[[0.0] * n_species] * n_classes,
                    water_tph=added,
                ),
            ],
        }
    )
