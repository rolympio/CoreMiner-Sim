"""Potência e geometria do moinho de bolas (experimental).

Equação principal: Bond na forma de Austin (1990), "A mill power equation for SAG mills",
Minerals & Metallurgical Processing, fev. 1990, p. 58, Eq. (6). Verificação cruzada:
forma de Bond/Rowland por tonelada de bolas (AusIMM MILLCALCv2a, 2004, pp. 15-16;
Soares & Almeida, Metso, eq. 4). Origem C; ver docs/models/projeto_inverso.md.
"""

from math import ceil, isfinite

from scipy.optimize import brentq

from coreminer.design.schema import MillDesign

# Densidade verdadeira das bolas de aço (t/m³), hipótese (origem D). Com a porosidade
# 0,4 do leito de Austin dá 0,6·7,8 = 4,68 t/m³, perto dos 4,7 implícitos na Tabela 1
# de Rogers, Austin & Brame (1986).
BALL_TRUE_DENSITY_T_M3 = 7.8
# Hipótese de projeto (origem D): diâmetro interno máximo de um único moinho. Fica
# abaixo do diâmetro crítico de 6,4 m estimado por Arbiter & Harris (1984, Tabela 6).
SINGLE_MILL_MAX_DIAMETER_M = 6.0
EXPERIMENTAL = (
    "Moinho: potência de Bond na forma de Austin (1990, Eq. 6), estimativa de projeto "
    "sem validação em planta; desvio de -1 % a -9 % frente a três moinhos publicados; "
    "densidade das bolas, L/D, enchimento, fração da velocidade crítica e diâmetro "
    "máximo são hipóteses (origem D)"
)


def mill_power_kw(
    diameter_m: float, length_m: float, ball_filling: float, critical_speed_fraction: float
) -> float:
    """Potência líquida (kW) de um moinho de bolas pela Eq. (6) de Austin (1990).

    P = 7,33·J·(1 − 0,937·J)·φc·(1 − 0,1/2^(9 − 10·φc))·ρb·L·D^2,3  [kW],
    com D e L internos aos revestimentos (m), J a fração volumétrica de enchimento por
    bolas, φc a fração da velocidade crítica e ρb = 7,8 t/m³ a densidade verdadeira das
    bolas. A equação não tem termo para a polpa nem para o tipo de descarga.
    """
    for nome, v in (("Diâmetro", diameter_m), ("Comprimento", length_m)):
        if not (isfinite(v) and v > 0):
            raise ValueError(f"{nome} deve ser positivo e finito (recebido {v})")
    for nome, v in (("Enchimento", ball_filling), ("Fração crítica", critical_speed_fraction)):
        if not (isfinite(v) and 0 < v < 1):
            raise ValueError(f"{nome} deve estar entre 0 e 1 (recebido {v})")
    j, phi = ball_filling, critical_speed_fraction
    return float(
        7.33
        * j
        * (1.0 - 0.937 * j)
        * phi
        * (1.0 - 0.1 / 2.0 ** (9.0 - 10.0 * phi))
        * BALL_TRUE_DENSITY_T_M3
        * length_m
        * diameter_m**2.3
    )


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
