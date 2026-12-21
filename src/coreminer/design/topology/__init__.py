"""Síntese de topologias de concentração (CCDS Etapa 2)."""

from coreminer.design.topology.blocks import (
    BLOCKS,
    FEED,
    BlockRole,
    BlockSpec,
    DesignVariable,
    Edge,
    Node,
    Topology,
)
from coreminer.design.topology.build import (
    NodeVariable,
    build_candidate_project,
    design_variables,
    product_port,
)
from coreminer.design.topology.grammar import (
    Rules,
    generate_topologies,
    rules_description,
    rules_from_request,
    validate_topology,
)

__all__ = [
    "BLOCKS",
    "FEED",
    "BlockRole",
    "BlockSpec",
    "DesignVariable",
    "Edge",
    "Node",
    "NodeVariable",
    "Rules",
    "Topology",
    "build_candidate_project",
    "design_variables",
    "generate_topologies",
    "product_port",
    "rules_description",
    "rules_from_request",
    "validate_topology",
]
