import numpy as np
import pytest

from coreminer.equipments.separation import SpeciesSplit, SpeciesSplitParams
from coreminer.sizing import SizeGrid
from coreminer.stream import Species, Stream

FEED = Stream(
    SizeGrid((200, 100)),
    (Species("hematite", 5.0), Species("quartz", 2.65)),
    np.array([[10.0, 20], [10, 20], [10, 20]]),
    50,
)


def separator(*recovery: float) -> SpeciesSplit:
    return SpeciesSplit(
        SpeciesSplitParams(recovery_to_concentrate=recovery, water_to_concentrate=0.2)
    )


def test_two_product_balance_matches_hand_calculation() -> None:
    out = separator(0.9, 0.1).calculate({"feed": FEED})
    concentrate, tailings = out["concentrate"], out["tailings"]
    assert concentrate.solids_by_species_tph == pytest.approx([27, 6])
    assert tailings.solids_by_species_tph == pytest.approx([3, 54])
    assert concentrate.water_tph + tailings.water_tph == pytest.approx(50)
    assert concentrate.solids_by_species_tph[0] / concentrate.solids_total_tph == pytest.approx(
        27 / 33
    )


def test_requires_one_recovery_per_species() -> None:
    with pytest.raises(ValueError, match="Informe 2 recuperações"):
        separator(0.9).calculate({"feed": FEED})
    with pytest.raises(ValueError, match="less than or equal"):
        separator(1.2, 0)
