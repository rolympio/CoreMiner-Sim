import math

import pytest

from coreminer.design.mill import (
    BALL_TRUE_DENSITY_T_M3,
    SINGLE_MILL_MAX_DIAMETER_M,
    mill_power_kw,
    size_mill,
)

# Moinhos publicados com potência impressa. A Eq. (6) de Austin (1990) dá potência
# líquida; os valores publicados são de motor ("uncorrected", Rogers et al. 1986) ou
# elétricos (Arbiter & Harris 1984), por isso a previsão deve ficar abaixo deles.
# Tolerâncias declaradas: Rogers ±5 %; Arbiter & Harris ±10 %, porque o 3060 kW deles
# vem de outra correlação ("practical power/ton figures") e não de medição.
PLANT_CASES = [
    # (D m, L m, J, fração crítica, potência publicada kW, tolerância relativa)
    pytest.param(3.35, 7.9, 0.35, 0.70, 1180.0, 0.05, id="Rogers1986-3.35m-grade"),
    pytest.param(5.0, 11.1, 0.335, 0.73, 4350.0, 0.05, id="Rogers1986-5.0m-transbordo"),
    pytest.param(
        5.5, 5.5, 0.4, 13.0 / (42.3 / math.sqrt(5.5)), 3060.0, 0.10, id="ArbiterHarris1984-5.5m"
    ),
]


@pytest.mark.parametrize(("d", "length", "j", "phi", "published", "tol"), PLANT_CASES)
def test_power_against_published_mills(
    d: float, length: float, j: float, phi: float, published: float, tol: float
) -> None:
    power = mill_power_kw(d, length, j, phi)
    assert power == pytest.approx(published, rel=tol)
    assert power < published  # líquida < motor/elétrica


def test_power_matches_independent_hand_calculation() -> None:
    # Passos em docs/models/projeto_inverso.md: D 4,0 m, L 6,0 m, J 0,35, φc 0,75.
    assert mill_power_kw(4.0, 6.0, 0.35, 0.75) == pytest.approx(1415.75, rel=1e-4)


def test_power_agrees_with_bond_rowland_per_ton_form() -> None:
    # Forma por tonelada de bolas (AusIMM/Metso, sem Ss), com a mesma massa de bolas
    # 0,6·ρb·(π/4)·D²·L·J da porosidade 0,4 de Austin: constantes iguais dentro de 0,4 %.
    d, length, j, phi = 4.0, 6.0, 0.35, 0.75
    kw_per_t = 4.879 * d**0.3 * (3.2 - 3 * j) * phi * (1 - 0.1 / 2 ** (9 - 10 * phi))
    balls_t = 0.6 * BALL_TRUE_DENSITY_T_M3 * math.pi / 4 * d**2 * length * j
    assert mill_power_kw(d, length, j, phi) == pytest.approx(kw_per_t * balls_t, rel=0.005)


def test_power_grows_with_diameter_and_length() -> None:
    base = mill_power_kw(4.0, 6.0, 0.35, 0.75)
    assert mill_power_kw(4.5, 6.0, 0.35, 0.75) > base
    assert mill_power_kw(4.0, 7.0, 0.35, 0.75) > base


@pytest.mark.parametrize(
    ("args", "match"),
    [
        ((0.0, 6.0, 0.35, 0.75), "Diâmetro"),
        ((4.0, -1.0, 0.35, 0.75), "Comprimento"),
        ((4.0, 6.0, 0.0, 0.75), "Enchimento"),
        ((4.0, 6.0, 1.0, 0.75), "Enchimento"),
        ((4.0, 6.0, 0.35, math.nan), "Fração crítica"),
        ((4.0, 6.0, 0.35, 1.2), "Fração crítica"),
    ],
)
def test_power_rejects_invalid_inputs(args: tuple[float, float, float, float], match: str) -> None:
    with pytest.raises(ValueError, match=match):
        mill_power_kw(*args)


def test_size_mill_reproduces_requested_power() -> None:
    m = size_mill(2000.0)
    assert m.n_mills == 1
    assert m.length_m == pytest.approx(1.5 * m.diameter_m)
    assert m.absorbed_power_kw == pytest.approx(2000.0, rel=0.01)
    power = mill_power_kw(m.diameter_m, m.length_m, m.ball_filling, m.critical_speed_fraction)
    assert power == pytest.approx(2000.0, rel=0.01)


def test_size_mill_passes_filling_and_speed_through() -> None:
    m = size_mill(2000.0, length_to_diameter=1.2, ball_filling=0.3, critical_speed_fraction=0.7)
    assert (m.ball_filling, m.critical_speed_fraction) == (0.3, 0.7)
    assert m.length_m == pytest.approx(1.2 * m.diameter_m)
    assert mill_power_kw(m.diameter_m, m.length_m, 0.3, 0.7) == pytest.approx(2000.0, rel=0.01)


def test_size_mill_splits_into_two_when_over_single_mill_limit() -> None:
    limit_kw = mill_power_kw(
        SINGLE_MILL_MAX_DIAMETER_M, 1.5 * SINGLE_MILL_MAX_DIAMETER_M, 0.35, 0.75
    )
    m = size_mill(1.5 * limit_kw)
    assert m.n_mills == 2
    assert m.diameter_m <= SINGLE_MILL_MAX_DIAMETER_M
    per_mill = mill_power_kw(m.diameter_m, m.length_m, m.ball_filling, m.critical_speed_fraction)
    assert 2 * per_mill == pytest.approx(1.5 * limit_kw, rel=0.01)
    assert m.absorbed_power_kw == pytest.approx(1.5 * limit_kw, rel=0.01)


@pytest.mark.parametrize("power", [0.0, -10.0, math.nan, math.inf])
def test_size_mill_rejects_non_positive_power(power: float) -> None:
    with pytest.raises(ValueError, match="Potência requerida"):
        size_mill(power)


def test_size_mill_rejects_tiny_power() -> None:
    with pytest.raises(ValueError, match="pequena demais"):
        size_mill(1e-12)


@pytest.mark.parametrize(
    ("kwargs", "match"),
    [
        ({"length_to_diameter": 0.0}, "L/D"),
        ({"ball_filling": 1.5}, "Enchimento"),
        ({"critical_speed_fraction": 0.0}, "Fração crítica"),
    ],
)
def test_size_mill_rejects_invalid_geometry(kwargs: dict[str, float], match: str) -> None:
    with pytest.raises(ValueError, match=match):
        size_mill(2000.0, **kwargs)
