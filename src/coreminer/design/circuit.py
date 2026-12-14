"""Circuito fechado de moagem montado como Project do simulador existente."""

from coreminer.design.schema import CycloneDesign, DesignRequest
from coreminer.equipments.comminution import HerbstFuerstenauMill
from coreminer.project import (
    ConnectionSpec,
    FeedSpec,
    PortRef,
    Position,
    Project,
    UnitSpec,
    solve,
)
from coreminer.solver.circuit import Port
from coreminer.stream import Stream

# Nitidez e água ao underflow do ciclone de partição. Origem D: valores de exemplo de
# PartitionCyclone.example_params, sem calibração.
CYCLONE_SHARPNESS = 2.0
WATER_TO_UNDERFLOW = 0.2

_LINKS = [
    (("misturador", "product"), ("moinho", "feed")),
    (("moinho", "product"), ("caixa", "first")),
    (("caixa", "product"), ("ciclone", "feed")),
    (("ciclone", "underflow"), ("misturador", "second")),
]


def feed_water_tph(request: DesignRequest) -> float:
    solids = sum(map(sum, request.feed_solids_tph))
    return solids * (100 - request.feed_solids_percent) / request.feed_solids_percent


def dilution_water_tph(
    request: DesignRequest, cyclone_feed_solids_tph: float, percent: float
) -> float:
    """Água na caixa para que a alimentação do ciclone tenha `percent` % de sólidos em massa.

    Com a fração de água ao underflow fixa (Rw), a água na alimentação do ciclone em regime é
    (água nova + diluição) / (1 − Rw), qualquer que seja o reciclo de sólidos. Negativo quando
    a água da alimentação nova já basta para diluir abaixo do alvo.
    """
    needed = cyclone_feed_solids_tph * (100 - percent) / percent
    return (1 - WATER_TO_UNDERFLOW) * needed - feed_water_tph(request)


def grinding_project(
    request: DesignRequest, mill_power_kw: float, d50c_um: float, sump_water_tph: float
) -> Project:
    """Misturador → moinho HF → caixa → ciclone de partição, underflow de volta ao misturador."""
    n = len(request.apertures_um) + 1
    mill = HerbstFuerstenauMill.example_params(n) | {"power_kw": mill_power_kw}
    cyclone = {
        "d50c_um": d50c_um,
        "sharpness": CYCLONE_SHARPNESS,
        "water_to_underflow": WATER_TO_UNDERFLOW,
    }
    return Project(
        name="Moagem em circuito fechado (projeto inverso)",
        apertures_um=request.apertures_um,
        species=request.species,
        units=[
            UnitSpec(id="misturador", type="core.mixer", position=Position(x=40, y=330)),
            UnitSpec(
                id="moinho", type="grinding.ball_mill_hf", params=mill, position=Position(x=260)
            ),
            UnitSpec(id="caixa", type="core.mixer", position=Position(x=520, y=60)),
            UnitSpec(
                id="ciclone",
                type="grinding.partition_cyclone",
                params=cyclone,
                position=Position(x=760, y=120),
            ),
        ],
        connections=[
            ConnectionSpec(source=PortRef(unit=a, port=b), target=PortRef(unit=c, port=d))
            for (a, b), (c, d) in _LINKS
        ],
        feeds=[
            FeedSpec(
                target=PortRef(unit="misturador", port="first"),
                solids_tph=request.feed_solids_tph,
                water_tph=feed_water_tph(request),
            ),
            FeedSpec(
                target=PortRef(unit="caixa", port="second"),
                solids_tph=[[0.0] * len(request.species)] * n,
                water_tph=sump_water_tph,
            ),
        ],
    )


def cyclone_feed(project: Project) -> Stream:
    """Alimentação do ciclone em regime (saída da caixa)."""
    return solve(project)[2].streams[Port("caixa", "product")]


def with_battery(project: Project, cyclones: CycloneDesign) -> Project:
    """Troca o ciclone de partição pela bateria Plitt dimensionada (mesmo id e posição).

    As unidades reserva (n_spare) não operam: só n_units entram em paralelo.
    """
    params = cyclones.params.model_dump() | {"units_in_parallel": cyclones.n_units}
    battery = {"type": "classification.cyclone_battery", "params": params}
    units = [u.model_copy(update=battery) if u.id == "ciclone" else u for u in project.units]
    return project.model_copy(update={"units": units})


def build_grinding_project(
    request: DesignRequest,
    mill_power_kw: float,
    d50c_um: float,
    cyclone_feed_solids_percent: float,
) -> Project:
    """Projeto com a água de diluição exata para o % de sólidos pedido no ciclone.

    O moinho HF e o ciclone de partição não leem a vazão de água, então uma simulação sem
    diluição dá os sólidos de regime e a água sai em forma fechada (sem iteração).
    Levanta ValueError se o alvo for mais denso do que a alimentação nova já permite.
    """
    dry = grinding_project(request, mill_power_kw, d50c_um, 0.0)
    water = dilution_water_tph(
        request, cyclone_feed(dry).solids_total_tph, cyclone_feed_solids_percent
    )
    if water < 0:
        raise ValueError(
            f"{cyclone_feed_solids_percent:.0f}% de sólidos no ciclone exige menos água do que "
            "a alimentação nova já traz"
        )
    return grinding_project(request, mill_power_kw, d50c_um, water)
