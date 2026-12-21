"""Gramática de topologias de concentração: regras, enumeração e validação.

Só estrutura (grafo de blocos); a montagem do `Project` e a simulação ficam nas Tasks 4 e 6.
"""

import hashlib
import json
from collections import deque
from dataclasses import dataclass
from itertools import product as cartesian

from coreminer.design.concentration_schema import ConcentrationRequest
from coreminer.design.topology.blocks import (
    BLOCKS,
    FEED,
    TECHNOLOGY,
    BlockRole,
    Edge,
    Node,
    Topology,
)

# Tetos configuráveis (iguais aos limites de ConcentrationRequest).
MAX_FLOTATION_STAGES = 3
MAX_SCAVENGERS = 2
MAX_REGRINDS = 2

FLOTATION = frozenset({BlockRole.ROUGHER, BlockRole.CLEANER, BlockRole.SCAVENGER})
PRE_FLOTATION = frozenset({BlockRole.DESLIME, BlockRole.MAGNETIC, BlockRole.SPIRAL})
# Reciclos declarados: (papel de origem, lado). Todos voltam à alimentação do rougher.
RECYCLES = frozenset(
    {
        (BlockRole.CLEANER, "tail"),
        (BlockRole.SCAVENGER, "conc"),
        (BlockRole.REGRIND, "product"),
    }
)
_PASS_THROUGH = frozenset({BlockRole.MIXER, BlockRole.REGRIND})


@dataclass(frozen=True)
class Rules:
    """Limites da gramática (padrões hipótese, origem D) e filtros de tecnologia do pedido."""

    max_flotation_stages: int = 2  # rougher + cleaners em série
    max_scavengers: int = 1
    max_regrinds: int = 1
    allowed: frozenset[str] | None = None  # None = todas; vazio = nenhuma
    forbidden: frozenset[str] = frozenset()
    magnetic_possible: bool = True

    def __post_init__(self) -> None:
        for value, ceiling, name in (
            (self.max_flotation_stages, MAX_FLOTATION_STAGES, "estágios de flotação"),
            (self.max_scavengers, MAX_SCAVENGERS, "scavengers"),
            (self.max_regrinds, MAX_REGRINDS, "remoagens"),
        ):
            if not 0 <= value <= ceiling:
                raise ValueError(f"{name}: entre 0 e o teto {ceiling} (recebido {value})")

    def permits(self, technologies: set[str]) -> bool:
        if self.allowed is not None and not technologies <= self.allowed:
            return False
        return not technologies & self.forbidden


def rules_from_request(request: ConcentrationRequest) -> Rules:
    allowed = request.allowed_technologies
    return Rules(
        max_flotation_stages=request.max_flotation_stages,
        max_scavengers=request.max_scavengers,
        max_regrinds=request.max_regrinds,
        allowed=None if allowed is None else frozenset(allowed),
        forbidden=frozenset(request.forbidden_technologies),
        # Fixo: o tambor magnético úmido sempre é opção; não é refinado pelas espécies.
        magnetic_possible=True,
    )


def rules_description() -> list[str]:
    """As regras da gramática em português, uma frase por regra."""
    return [
        "A concentração começa no overflow do ciclone da moagem primária (Etapa 1).",
        "Ordem fixa: deslamagem, depois pré-concentração, depois flotação reversa; "
        "deslamagem e pré-concentração entram no máximo uma vez e nunca depois da flotação.",
        "Pré-concentração: nenhuma, tambor magnético úmido ou espiral.",
        "A gramática sempre permite o tambor magnético úmido como opção de pré-concentração; "
        "isso não é refinado a partir dos dados das espécies (hipótese, origem D). Os parâmetros "
        "de exemplo dão à espécie de ferro teor magnético 1,0 (otimista), e um tambor úmido "
        "sobre hematita pode não fazer sentido industrial: é uma pergunta para o dono.",
        "Flotação reversa de ferro: o concentrado de ferro sai pela porta `tails` "
        "e o quartzo pela espuma (`froth`).",
        f"Flotação: um rougher mais até {MAX_FLOTATION_STAGES - 1} cleaners em série "
        "(padrão: até 2 estágios no total, hipótese, origem D).",
        f"Scavengers em série sobre o rejeito do rougher: até {MAX_SCAVENGERS} "
        "(padrão 1, hipótese, origem D).",
        f"Remoagem do intermediário (moinho + ciclone): até {MAX_REGRINDS} (padrão 1, "
        "hipótese, origem D); só existe com flotação e com cleaner ou scavenger; com uma "
        "remoagem, todos os intermediários são juntados; com duas, uma por grupo.",
        "Reciclos permitidos, todos para a alimentação do rougher: rejeito do cleaner, "
        "concentrado do scavenger e produto da remoagem; qualquer outro ciclo é erro.",
        "Cada entrada recebe exatamente uma corrente; correntes são juntadas por misturadores "
        "explícitos (core.mixer).",
        "Saída sem destino é rejeito final; o produto é declarado e não pode ter destino.",
        "Deslamagem (hipótese, origem D): ciclone em corte fino, as lamas do overflow são "
        "rejeitadas e o underflow segue.",
        "Espiral (hipótese, origem D): o misto sai sem destino, junto do rejeito.",
        "Tecnologias proibidas removem toda topologia que as usa; com uma lista de permitidas, "
        "só ficam topologias que usam apenas essas; lista vazia não gera nada.",
        "Limites das variáveis de projeto de cada bloco: hipótese, origem D, em torno da escala "
        "dos parâmetros de exemplo dos equipamentos.",
        "Sem espessamento nesta etapa; ids são o hash curto da estrutura e a ordem vai do "
        "circuito mais simples ao mais complexo.",
    ]


def topology_id(nodes: tuple[Node, ...], edges: tuple[Edge, ...], product: tuple[str, str]) -> str:
    """Hash curto (8 hex de sha1) da estrutura em ordem canônica; ignora a descrição."""
    canonical = {
        "nodes": sorted([n.id, n.role.value] for n in nodes),
        "edges": sorted([e.src, e.src_side, e.dst, e.dst_port, e.recycle] for e in edges),
        "product": list(product),
    }
    data = json.dumps(canonical, sort_keys=True).encode()
    return hashlib.sha1(data, usedforsecurity=False).hexdigest()[:8]


def validate_topology(t: Topology) -> list[str]:
    """Erros estruturais da topologia; lista vazia = válida."""
    errors: list[str] = []
    roles = {n.id: n.role for n in t.nodes}
    if len(roles) != len(t.nodes) or FEED in roles:
        errors.append("Ids de nó repetidos ou iguais à fonte FEED")
    if not any(r is not BlockRole.MIXER for r in roles.values()):
        errors.append("Nenhum bloco de concentração")

    sources: dict[tuple[str, str], int] = {}
    fed: dict[tuple[str, str], int] = {}
    outgoing: dict[str, list[Edge]] = {n: [] for n in roles}
    for e in t.edges:
        if e.src == FEED:
            if e.src_side != "product":
                errors.append(f"A fonte FEED só tem o lado 'product' (recebido {e.src_side!r})")
        elif e.src not in roles:
            errors.append(f"Aresta sai de nó inexistente: {e.src}")
            continue
        elif e.src_side not in BLOCKS[roles[e.src]].ports:
            errors.append(f"{e.src} não tem o lado {e.src_side!r}")
        else:
            outgoing[e.src].append(e)
        if e.dst not in roles:
            errors.append(f"Aresta chega a nó inexistente: {e.dst}")
            continue
        if e.dst_port not in BLOCKS[roles[e.dst]].inputs:
            errors.append(f"{e.dst} não tem a entrada {e.dst_port!r}")
        sources[(e.src, e.src_side)] = sources.get((e.src, e.src_side), 0) + 1
        fed[(e.dst, e.dst_port)] = fed.get((e.dst, e.dst_port), 0) + 1
        if e.recycle and (e.src == FEED or (roles[e.src], e.src_side) not in RECYCLES):
            errors.append(f"Reciclo não declarado: {e.src}.{e.src_side} → {e.dst}")

    for (src, side), count in sources.items():
        if count > 1:
            errors.append(f"A saída {src}.{side} vai para mais de um destino")
    if sources.get((FEED, "product"), 0) != 1:
        errors.append("A fonte FEED precisa de exatamente um destino")
    for node, role in roles.items():
        for port in BLOCKS[role].inputs:
            count = fed.get((node, port), 0)
            if count == 0:
                errors.append(f"A entrada {node}.{port} não recebe corrente")
            elif count > 1:
                errors.append(f"A entrada {node}.{port} recebe mais de uma corrente")

    p_node, p_side = t.product
    if p_node not in roles or p_side not in BLOCKS[roles[p_node]].ports:
        errors.append(f"Produto inexistente: {p_node}.{p_side}")
    elif (p_node, p_side) in sources:
        errors.append(f"O produto {p_node}.{p_side} não pode ter destino")
    if errors:
        return errors

    # Sem as arestas de reciclo, o grafo tem de ser acíclico (Kahn).
    forward = [e for e in t.edges if not e.recycle and e.src != FEED]
    indegree = {n: 0 for n in roles}
    for e in forward:
        indegree[e.dst] += 1
    queue = deque(n for n, d in indegree.items() if d == 0)
    seen = 0
    while queue:
        n = queue.popleft()
        seen += 1
        for e in outgoing[n]:
            if not e.recycle:
                indegree[e.dst] -= 1
                if indegree[e.dst] == 0:
                    queue.append(e.dst)
    if seen != len(roles):
        errors.append("Há ciclo sem aresta de reciclo declarada")
        return errors

    # Tudo alcançável a partir da alimentação.
    reach = {next(e.dst for e in t.edges if e.src == FEED)}
    stack = list(reach)
    while stack:
        for e in outgoing[stack.pop()]:
            if e.dst not in reach:
                reach.add(e.dst)
                stack.append(e.dst)
    if missing := sorted(set(roles) - reach):
        errors.append(f"Nós sem origem na alimentação: {missing}")

    # Reciclos (e a remoagem) voltam à alimentação do rougher, passando só por misturadores
    # e remoagem.
    for e in t.edges:
        if not e.recycle:
            continue
        node, hops = e.dst, 0
        while roles[node] in _PASS_THROUGH and outgoing[node] and hops <= len(roles):
            node, hops = outgoing[node][0].dst, hops + 1
        if roles[node] is not BlockRole.ROUGHER:
            errors.append(f"O reciclo {e.src}.{e.src_side} não volta ao rougher")
    for node, role in roles.items():
        if role is BlockRole.REGRIND and not all(e.recycle for e in outgoing[node]):
            errors.append(f"A remoagem {node} só pode devolver ao rougher")

    # Deslamagem e pré-concentração: no máximo uma vez cada, nunca depois da flotação.
    if sum(r is BlockRole.DESLIME for r in roles.values()) > 1:
        errors.append("Deslamagem no máximo uma vez")
    if sum(r in (BlockRole.MAGNETIC, BlockRole.SPIRAL) for r in roles.values()) > 1:
        errors.append("Pré-concentração no máximo uma vez")
    parents: dict[str, list[str]] = {n: [] for n in roles}
    for e in forward:
        parents[e.dst].append(e.src)
    for node, role in roles.items():
        if role not in PRE_FLOTATION:
            continue
        stack, up = [node], set()
        while stack:
            for p in parents[stack.pop()]:
                if p not in up:
                    up.add(p)
                    stack.append(p)
        if any(roles[p] in FLOTATION for p in up):
            errors.append(f"{node} ({role.value}) não pode vir depois da flotação")
    return errors


def _describe(
    deslime: bool, pre: BlockRole | None, cleaners: int, scavengers: int, regrinds: int, flot: bool
) -> str:
    parts = []
    if deslime:
        parts.append("deslamagem")
    if pre is BlockRole.MAGNETIC:
        parts.append("separação magnética")
    elif pre is BlockRole.SPIRAL:
        parts.append("espiral")
    if flot:
        text = f"flotação reversa (rougher + {cleaners} cleaner(s) + {scavengers} scavenger(s)"
        parts.append(text + (f", {regrinds} remoagem(ns))" if regrinds else ")"))
    return " → ".join(parts).capitalize()


def _build(
    deslime: bool, pre: BlockRole | None, flot: bool, cleaners: int, scavengers: int, regrinds: int
) -> Topology | None:
    nodes: list[Node] = []
    edges: list[Edge] = []
    roles: dict[str, BlockRole] = {}

    def add(node_id: str, role: BlockRole) -> str:
        nodes.append(Node(node_id, role))
        roles[node_id] = role
        return node_id

    def link(src: tuple[str, str], dst: str, port: str = "feed") -> None:
        recycle = src[0] != FEED and (roles[src[0]], src[1]) in RECYCLES
        edges.append(Edge(src[0], src[1], dst, port, recycle))

    def join(streams: list[tuple[str, str]], prefix: str) -> tuple[str, str]:
        current = streams[0]
        for i, other in enumerate(streams[1:], 1):
            mixer = add(f"{prefix}{i}", BlockRole.MIXER)
            link(current, mixer, "first")
            link(other, mixer, "second")
            current = (mixer, "product")
        return current

    current = (FEED, "product")
    if deslime:
        link(current, add("deslamagem", BlockRole.DESLIME))
        current = ("deslamagem", "conc")
    if pre is not None:
        pre_id = add("magnetica" if pre is BlockRole.MAGNETIC else "espiral", pre)
        link(current, pre_id)
        current = (pre_id, "conc")
    product = current
    if flot:
        rougher = add("rougher", BlockRole.ROUGHER)
        product = (rougher, "conc")
        cleaner_tails: list[tuple[str, str]] = []
        for i in range(1, cleaners + 1):
            link(product, add(f"cleaner{i}", BlockRole.CLEANER))
            product = (f"cleaner{i}", "conc")
            cleaner_tails.append((f"cleaner{i}", "tail"))
        tail = (rougher, "tail")
        scavenger_concs: list[tuple[str, str]] = []
        for j in range(1, scavengers + 1):
            link(tail, add(f"scavenger{j}", BlockRole.SCAVENGER))
            tail = (f"scavenger{j}", "tail")
            scavenger_concs.append((f"scavenger{j}", "conc"))
        middlings = cleaner_tails + scavenger_concs
        groups = [g for g in (cleaner_tails, scavenger_concs) if g]
        if regrinds > len(groups):
            return None  # sem intermediário para remoer
        if regrinds == 1:
            groups = [middlings]
        returned = middlings if regrinds == 0 else []
        for k, group in enumerate(groups[:regrinds], 1):
            regrind = add(f"remoagem{k}", BlockRole.REGRIND)
            link(join(group, f"mistura_remoagem{k}_"), regrind)
            returned.append((regrind, "product"))
        link(join([current, *returned], "mistura_rougher"), rougher)
    nodes_t, edges_t = tuple(nodes), tuple(edges)
    return Topology(
        id=topology_id(nodes_t, edges_t, product),
        nodes=nodes_t,
        edges=edges_t,
        product=product,
        description=_describe(deslime, pre, cleaners, scavengers, regrinds, flot),
    )


def generate_topologies(rules: Rules) -> list[Topology]:
    """Topologias válidas e distintas permitidas pelas regras, da mais simples à mais complexa."""
    pres: list[BlockRole | None] = [None, BlockRole.SPIRAL]
    if rules.magnetic_possible:
        pres.insert(1, BlockRole.MAGNETIC)
    flotations = [(False, 0, 0, 0)]
    if rules.max_flotation_stages >= 1:
        flotations += [
            (True, c, s, r)
            for c, s, r in cartesian(
                range(rules.max_flotation_stages),
                range(rules.max_scavengers + 1),
                range(rules.max_regrinds + 1),
            )
        ]
    found: dict[str, tuple[int, int, Topology]] = {}
    for order, (pre, deslime, (flot, c, s, r)) in enumerate(
        cartesian(pres, (False, True), flotations)
    ):
        t = _build(deslime, pre, flot, c, s, r)
        if t is None or not t.nodes or validate_topology(t):
            continue  # circuito vazio ou inválido
        technologies = {TECHNOLOGY[n.role] for n in t.nodes if n.role in TECHNOLOGY}
        if not rules.permits(technologies):
            continue
        size = sum(n.role is not BlockRole.MIXER for n in t.nodes)
        found.setdefault(t.id, (size, order, t))
    return [t for _, _, t in sorted(found.values(), key=lambda x: x[:2])]
