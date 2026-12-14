"""Potência e geometria do moinho de bolas (experimental).

Equação de Bond/Rowland por tonelada de bolas, conforme AusIMM MILLCALCv2a (2004),
pp. 15-16 (que cita Mular & Jergensen, p. 402) e Soares & Almeida (Metso), eq. 4.
Origem C (literatura), sem exemplo resolvido da fonte verificado; ver
docs/models/projeto_inverso.md.
"""

from math import ceil, isfinite, pi

from scipy.optimize import brentq

from coreminer.design.schema import MillDesign

# Densidade aparente da carga de bolas (t/m³), AusIMM MILLCALCv2a p. 16 (origem C).
BALL_CHARGE_DENSITY_T_M3 = 4.6
# Hipótese de projeto (origem D): diâmetro interno máximo de um único moinho.
SINGLE_MILL_MAX_DIAMETER_M = 6.0
EXPERIMENTAL = (
    "Moinho: potência de Bond/Rowland (AusIMM MILLCALCv2a; Soares & Almeida, eq. 4), "
    "sem exemplo resolvido da fonte verificado; Ss = 0; L/D, enchimento, fração da "
    "velocidade crítica e diâmetro máximo são hipóteses (origem D)"
)


def mill_power_kw(
    diameter_m: float, length_m: float, ball_filling: float, critical_speed_fraction: float
) -> float:
    """Potência líquida (kW) de um moinho de bolas com descarga por transbordo.

    P = kWb · M_bolas, com
    kWb = 4,879·D^0,3·(3,2 − 3·J)·Cs·(1 − 0,1/2^(9 − 10·Cs)) + Ss  [kW/t de bolas] e
    M_bolas = 4,6 t/m³ · (π/4)·D²·L·J.
    D e L são internos aos revestimentos (m), J é a fração volumétrica da carga de bolas
    e Cs é a fração da velocidade crítica. O fator de tamanho de bola Ss é tomado como
    zero: a fonte só o aplica a D > 3,3 m e a assinatura não recebe o tamanho de bola.
    """
    for nome, v in (("Diâmetro", diameter_m), ("Comprimento", length_m)):
        if not (isfinite(v) and v > 0):
            raise ValueError(f"{nome} deve ser positivo e finito (recebido {v})")
    for nome, v in (("Enchimento", ball_filling), ("Fração crítica", critical_speed_fraction)):
        if not (isfinite(v) and 0 < v < 1):
            raise ValueError(f"{nome} deve estar entre 0 e 1 (recebido {v})")
    j, cs = ball_filling, critical_speed_fraction
    kw_per_t = (
        4.879 * diameter_m**0.3 * (3.2 - 3.0 * j) * cs * (1.0 - 0.1 / 2.0 ** (9.0 - 10.0 * cs))
    )
    balls_t = BALL_CHARGE_DENSITY_T_M3 * pi / 4.0 * diameter_m**2 * length_m * j
    return float(kw_per_t * balls_t)


def size_mill(
    required_power_kw: float,
    *,
    length_to_diameter: float = 1.5,
    ball_filling: float = 0.35,
    critical_speed_fraction: float = 0.75,
) -> MillDesign:
    """Moinho(s) que absorvem a potência pedida; resultado experimental.

    Os padrões de L/D (1,5), enchimento (0,35) e fração da velocidade crítica (0,75)
    são hipóteses de projeto (origem D), assim como o diâmetro máximo de um moinho
    (SINGLE_MILL_MAX_DIAMETER_M). Acima dele a potência é dividida igualmente entre
    n moinhos iguais. ``diameter_m`` e ``length_m`` são de cada moinho;
    ``absorbed_power_kw`` é a potência total dos n moinhos.
    """
    if not (isfinite(required_power_kw) and required_power_kw > 0):
        raise ValueError(
            f"Potência requerida deve ser positiva e finita (recebida {required_power_kw})"
        )
    if not (isfinite(length_to_diameter) and length_to_diameter > 0):
        raise ValueError(f"L/D deve ser positivo e finito (recebido {length_to_diameter})")

    def power(d: float) -> float:
        return mill_power_kw(d, length_to_diameter * d, ball_filling, critical_speed_fraction)

    n = max(1, ceil(required_power_kw / power(SINGLE_MILL_MAX_DIAMETER_M)))
    target = required_power_kw / n
    d_low = 1e-3
    if power(d_low) >= target:
        raise ValueError(f"Potência requerida pequena demais ({required_power_kw} kW)")
    d = float(brentq(lambda x: power(x) - target, d_low, SINGLE_MILL_MAX_DIAMETER_M, xtol=1e-9))
    return MillDesign(
        diameter_m=d,
        length_m=length_to_diameter * d,
        absorbed_power_kw=n * power(d),
        ball_filling=ball_filling,
        critical_speed_fraction=critical_speed_fraction,
        n_mills=n,
    )
