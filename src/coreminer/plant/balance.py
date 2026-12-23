"""Balanço metalúrgico de dois produtos (concentrado e rejeito)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class TwoProductBalance:
    concentrate_tph: float
    tailings_tph: float
    mass_recovery: float  # fração mássica no concentrado
    tailings_grade_percent: float


def two_product_balance(
    feed_tph: float, feed_grade: float, conc_grade: float, recovery: float
) -> TwoProductBalance:
    """Concentrado = F·R·f/c (teores em %, recuperação metalúrgica em fração 0–1)."""
    if feed_tph <= 0 or not 0 < recovery <= 1:
        raise ValueError("alimentação deve ser > 0 e recuperação em (0, 1]")
    if not 0 < feed_grade < conc_grade <= 100:
        raise ValueError("exige 0 < teor de alimentação < teor do concentrado ≤ 100")
    conc = feed_tph * recovery * feed_grade / conc_grade
    if conc > feed_tph:
        raise ValueError("balanço inviável: concentrado maior que a alimentação")
    tail = feed_tph - conc
    metal_tail = feed_tph * feed_grade - conc * conc_grade
    return TwoProductBalance(conc, tail, conc / feed_tph, metal_tail / tail if tail else 0.0)
