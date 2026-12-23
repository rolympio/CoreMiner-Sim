from typing import Any

import pytest
from pydantic import ValidationError

from coreminer.plant.balance import two_product_balance
from coreminer.plant.criteria import DesignCriteria

NOM = {"value": 500.0, "origin": "D"}


def test_didactic_case_matches_reference() -> None:
    c = DesignCriteria(nominal_tph=NOM, effective_hours_per_year=7000)
    assert c.annual_feed_t == 3_500_000
    b = two_product_balance(500, 45, 65, 0.85)
    assert b.concentrate_tph == pytest.approx(294.23, abs=0.005)
    assert b.tailings_tph == pytest.approx(205.77, abs=0.005)
    assert b.concentrate_tph * 7000 == pytest.approx(2_059_615, abs=5)
    assert b.mass_recovery == pytest.approx(0.5885, abs=1e-4)
    # metal no rejeito = 15% do metal da alimentação (1 − R)
    assert b.tailings_grade_percent == pytest.approx(500 * 45 * 0.15 / b.tailings_tph, rel=1e-3)
    assert b.tailings_grade_percent == pytest.approx(16.40, abs=0.01)


def test_factors_applied_once() -> None:
    c = DesignCriteria(nominal_tph=NOM, availability=0.9, utilization=0.95, design_factor=1.1)
    assert c.effective_hours == pytest.approx(8760 * 0.855)
    assert c.design_tph == pytest.approx(550)  # fator de projeto não toca a produção
    assert c.annual_feed_t == pytest.approx(500 * 8760 * 0.855)


@pytest.mark.parametrize(
    "kw",
    [
        {},  # nada
        {"availability": 0.9},  # só um dos dois
        {"availability": 0.9, "utilization": 0.9, "effective_hours_per_year": 7000},  # dupla via
        {"effective_hours_per_year": 9000, "operating_days": 300},  # acima do programado
    ],
)
def test_invalid_criteria(kw: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        DesignCriteria(nominal_tph=NOM, **kw)


@pytest.mark.parametrize(
    "args", [(500, 65, 45, 0.85), (500, 45, 65, 0), (0, 45, 65, 0.8), (500, 45, 65, 1.5)]
)
def test_balance_rejects_infeasible(args: tuple[float, ...]) -> None:
    with pytest.raises(ValueError, match=r"deve ser|exige"):
        two_product_balance(*args)


def test_balance_full_recovery_is_feasible() -> None:
    assert two_product_balance(500, 45, 65, 1.0).concentrate_tph == pytest.approx(346.15, abs=0.01)
