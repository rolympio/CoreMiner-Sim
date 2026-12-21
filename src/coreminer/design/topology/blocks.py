"""Blocos da gramática de topologias: papel → equipamento, portas e variáveis de projeto.

Todos os limites das variáveis são hipótese, origem D: escolhidos em torno da escala dos
parâmetros de exemplo dos equipamentos (`example_params`), sem dado de planta.
"""

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Literal


class BlockRole(StrEnum):
    DESLIME = "deslime"
    MAGNETIC = "magnetic"
    SPIRAL = "spiral"
    ROUGHER = "rougher"
    CLEANER = "cleaner"
    SCAVENGER = "scavenger"
    REGRIND = "regrind"
    THICKEN = "thicken"  # reservado para etapas futuras; o gerador nunca o emite
    MIXER = "mixer"  # junção explícita de duas correntes (core.mixer)


@dataclass(frozen=True)
class DesignVariable:
    name: str
    param: str  # parâmetro do equipamento que recebe o valor
    equipment_type: str  # em blocos compostos (remoagem), diz a qual equipamento se aplica
    low: float
    high: float
    note: str  # justificativa da faixa
    integer: bool = False  # o otimizador pode tratar como contínua e arredondar
    origin: Literal["D"] = "D"


@dataclass(frozen=True)
class BlockSpec:
    equipment_type: str
    ports: dict[str, str]  # lado ("conc", "tail", "middlings", "product") → porta de saída
    inputs: tuple[str, ...] = ("feed",)
    variables: tuple[DesignVariable, ...] = ()
    inner_types: tuple[str, ...] = ()  # equipamentos de um bloco composto, expandido na Task 4
    note: str = ""

    @property
    def input_port(self) -> str:
        return self.inputs[0]


_FLOT = "concentration.flotation"
_FLOTATION_VARS = (
    DesignVariable(
        "residence_min",
        "residence_min",
        _FLOT,
        1.0,
        10.0,
        "exemplo 3 min; faixa de bancos de flotação de 1 a 10 min",
    ),
    DesignVariable(
        "cells", "cells", _FLOT, 2.0, 12.0, "exemplo 6 células; de 2 a 12 por banco", True
    ),
)
# Flotação reversa de minério de ferro: o quartzo sobe na espuma (`froth`) e o
# concentrado de ferro sai pelo afundado (`tails`).
_REVERSE = {"conc": "tails", "tail": "froth"}
_REVERSE_NOTE = "flotação reversa: ferro sai em `tails`, quartzo em `froth`"

BLOCKS: dict[BlockRole, BlockSpec] = {
    BlockRole.DESLIME: BlockSpec(
        "grinding.partition_cyclone",
        {"conc": "underflow", "tail": "overflow"},
        variables=(
            DesignVariable(
                "deslime_d50c_um",
                "d50c_um",
                "grinding.partition_cyclone",
                5.0,
                40.0,
                "corte fino de deslamagem (o ciclone de moagem do exemplo corta em 125 µm)",
            ),
        ),
        note="hipótese, origem D: as lamas (overflow) são o rejeito; o underflow segue",
    ),
    BlockRole.MAGNETIC: BlockSpec(
        "concentration.wet_drum_magnetic",
        {"conc": "concentrate", "tail": "tailings"},
        variables=(
            DesignVariable(
                "gv50",
                "gv50",
                "concentration.wet_drum_magnetic",
                0.03,
                0.3,
                "exemplo 0,09; de um terço a pouco mais de 3 vezes o exemplo",
            ),
            DesignVariable(
                "water_to_tailings",
                "water_to_tailings",
                "concentration.wet_drum_magnetic",
                0.5,
                0.95,
                "exemplo 0,784; fração de água ao rejeito",
            ),
        ),
    ),
    BlockRole.SPIRAL: BlockSpec(
        "concentration.spiral_3p",
        {"conc": "concentrate", "tail": "tailings", "middlings": "middlings"},
        variables=(
            DesignVariable(
                "units_in_parallel",
                "units_in_parallel",
                "concentration.spiral_3p",
                10.0,
                120.0,
                "exemplo 40 espirais; de um quarto a 3 vezes o exemplo",
                True,
            ),
        ),
        note="hipótese, origem D: o misto (middlings) sai sem destino, junto do rejeito",
    ),
    BlockRole.ROUGHER: BlockSpec(_FLOT, _REVERSE, variables=_FLOTATION_VARS, note=_REVERSE_NOTE),
    BlockRole.CLEANER: BlockSpec(_FLOT, _REVERSE, variables=_FLOTATION_VARS, note=_REVERSE_NOTE),
    BlockRole.SCAVENGER: BlockSpec(_FLOT, _REVERSE, variables=_FLOTATION_VARS, note=_REVERSE_NOTE),
    BlockRole.REGRIND: BlockSpec(
        "grinding.partition_cyclone",
        {"product": "overflow"},
        variables=(
            DesignVariable(
                "regrind_power_kw",
                "power_kw",
                "grinding.ball_mill_hf",
                50.0,
                800.0,
                "o moinho do exemplo tem 616 kW; a remoagem trata só o intermediário",
            ),
            DesignVariable(
                "regrind_d50c_um",
                "d50c_um",
                "grinding.partition_cyclone",
                20.0,
                80.0,
                "corte mais fino que o da moagem primária (125 µm no exemplo)",
            ),
        ),
        inner_types=("core.mixer", "grinding.ball_mill_hf", "grinding.partition_cyclone"),
        note="moinho + ciclone em circuito fechado; só o overflow volta à flotação",
    ),
    BlockRole.THICKEN: BlockSpec("dewatering.thickener", {"conc": "underflow"}),
    BlockRole.MIXER: BlockSpec("core.mixer", {"product": "product"}, ("first", "second")),
}

# Tecnologia do pedido que cada papel usa (MIXER e THICKEN não contam).
TECHNOLOGY: dict[BlockRole, str] = {
    BlockRole.DESLIME: "deslime",
    BlockRole.MAGNETIC: "magnetic",
    BlockRole.SPIRAL: "spiral",
    BlockRole.ROUGHER: "flotation",
    BlockRole.CLEANER: "flotation",
    BlockRole.SCAVENGER: "flotation",
    BlockRole.REGRIND: "regrind",
}

FEED = "FEED"  # fonte: overflow do ciclone da moagem primária (Etapa 1), lado "product"


@dataclass(frozen=True)
class Node:
    id: str
    role: BlockRole


@dataclass(frozen=True)
class Edge:
    src: str
    src_side: str
    dst: str
    dst_port: str = "feed"
    recycle: bool = False


@dataclass(frozen=True)
class Topology:
    id: str
    nodes: tuple[Node, ...]
    edges: tuple[Edge, ...]
    product: tuple[str, str]  # (nó, lado)
    description: str = field(compare=False)

    @property
    def rejects(self) -> tuple[tuple[str, str], ...]:
        """Saídas sem aresta e que não são o produto: rejeitos finais."""
        used = {(e.src, e.src_side) for e in self.edges} | {self.product}
        return tuple(
            (n.id, side)
            for n in self.nodes
            for side in BLOCKS[n.role].ports
            if (n.id, side) not in used
        )
