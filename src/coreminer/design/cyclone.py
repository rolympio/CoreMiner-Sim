"""Dimensionamento da bateria de hidrociclones pelas correlações de Plitt."""

from scipy.optimize import brentq

from coreminer.design.schema import CycloneDesign
from coreminer.equipments.cyclones import PlittCyclone, PlittCycloneParams
from coreminer.stream import Stream

# Proporções geométricas relativas ao diâmetro Dc. Origem D (hipótese de engenharia):
# repetem a geometria de exemplo do PlittCyclone (Dc 25, Di 6, Do 8, Du 5, h 60 cm),
# sem fonte de literatura verificada.
INLET_RATIO = 0.24  # Di/Dc
VORTEX_RATIO = 0.32  # Do/Dc
APEX_RATIO = 0.20  # Du/Dc
FREE_VORTEX_RATIO = 2.4  # h/Dc

# Faixa de diâmetros pesquisada (cm). Origem D.
MIN_CYCLONE_CM = 2.0
MAX_CYCLONE_CM = 250.0
MAX_UNITS = 40
N_SPARE = 1

# Espelham _MIN_PRESSURE_KPA e _MAX_PRESSURE_KPA de equipments/cyclones.py (privados):
# fora dela o PlittCyclone já avisa classificação instável ou pressão alta.
PLITT_PRESSURE_RANGE_KPA = (30.0, 250.0)


def _params(cyclone_cm: float) -> PlittCycloneParams:
    return PlittCycloneParams(
        cyclone_cm=cyclone_cm,
        inlet_cm=INLET_RATIO * cyclone_cm,
        vortex_cm=VORTEX_RATIO * cyclone_cm,
        apex_cm=APEX_RATIO * cyclone_cm,
        free_vortex_cm=FREE_VORTEX_RATIO * cyclone_cm,
    )


def size_cyclone_battery(
    feed: Stream,
    target_d50c_um: float,
    *,
    pressure_band_kpa: tuple[float, float] = (50.0, 150.0),
) -> CycloneDesign:
    """Menor número de ciclones iguais que dá o d50c alvo com pressão na faixa.

    Com as proporções fixas, o d50c cresce com Dc; para cada n resolve-se Dc
    (brentq) e confere-se a pressão. Faixa de pressão padrão: origem D.
    """
    low, high = pressure_band_kpa
    min_p, max_p = PLITT_PRESSURE_RANGE_KPA
    if not (min_p <= low < high <= max_p):
        raise ValueError(
            f"Faixa de pressão ({low:g}, {high:g}) kPa deve ficar dentro de "
            f"{min_p:g} a {max_p:g} kPa, faixa de validade adotada para Plitt"
        )
    if not target_d50c_um > 0:
        raise ValueError("d50c alvo deve ser maior que zero")

    reason = ""
    for n in range(1, MAX_UNITS + 1):
        unit_feed = Stream(feed.grid, feed.species, feed.solids_tph / n, feed.water_tph / n)

        def d50_error(cyclone_cm: float, unit_feed: Stream = unit_feed) -> float:
            perf = PlittCyclone(_params(cyclone_cm)).performance(unit_feed)
            return perf.d50c_um - target_d50c_um

        lo_err, hi_err = d50_error(MIN_CYCLONE_CM), d50_error(MAX_CYCLONE_CM)
        if lo_err > 0 or hi_err < 0:
            reason = (
                f"d50c alvo {target_d50c_um:g} µm fora do alcance físico com "
                f"ciclones de {MIN_CYCLONE_CM:g} a {MAX_CYCLONE_CM:g} cm"
            )
            continue
        cyclone_cm = float(brentq(d50_error, MIN_CYCLONE_CM, MAX_CYCLONE_CM, rtol=1e-6))
        params = _params(cyclone_cm)
        perf = PlittCyclone(params).performance(unit_feed)
        if low <= perf.pressure_kpa <= high:
            return CycloneDesign(
                n_units=n,
                n_spare=N_SPARE,
                params=params,
                pressure_kpa=perf.pressure_kpa,
                d50c_um=perf.d50c_um,
                warnings=[
                    "Proporções Di/Dc, Do/Dc, Du/Dc e h/Dc são hipóteses (origem D)",
                    f"Faixa de pressão {low:g} a {high:g} kPa é hipótese (origem D)",
                    "Correlações de Plitt sem calibração (F1-F4 = 1): experimental",
                ],
            )
        reason = (
            f"pressão {perf.pressure_kpa:.1f} kPa fora da faixa {low:g} a {high:g} kPa "
            f"para o d50c alvo {target_d50c_um:g} µm"
        )
    raise ValueError(f"Nenhuma bateria de 1 a {MAX_UNITS} ciclones atende: {reason}")
