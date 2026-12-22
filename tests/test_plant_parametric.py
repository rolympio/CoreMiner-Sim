import pytest

from coreminer.plant.parametric import camm_mill_estimate


def test_flotation_one_product_hand_calc() -> None:
    # 10 000 st/d = 10 000 · 0,9072 / 24 t/h. Conta manual: 92 600 · 10 000^0,667
    # = 92 600 · e^(0,667 · ln 10 000) = 92 600 · 465,2 ≈ US$ 43,1 milhões (1989)
    e = camm_mill_estimate("flot1", 10_000 * 0.9072 / 24, index_target=911.9)
    assert e.capacity_st_d == pytest.approx(10_000)
    assert e.capital_usd_1989 == pytest.approx(43.08e6, rel=2e-3)
    assert e.opex_usd_per_st_1989 == pytest.approx(121 * 10_000**-0.335, rel=1e-9)
    assert e.update_factor == pytest.approx(1.0)


def test_update_by_index_ratio() -> None:
    e = camm_mill_estimate("flot2", 500, index_target=1823.8)  # o dobro do índice de 1989
    assert e.update_factor == pytest.approx(2.0)
    assert e.capital_usd == pytest.approx(2 * e.capital_usd_1989)


@pytest.mark.parametrize(
    ("model", "tph"),
    [("gravity", 500), ("flot1", 5), ("flot1", 2_000)],
)
def test_extrapolation_is_blocked(model: str, tph: float) -> None:
    with pytest.raises(ValueError, match="fora da faixa"):
        camm_mill_estimate(model, tph, index_target=911.9)


def test_unknown_model_and_bad_index() -> None:
    with pytest.raises(ValueError, match="desconhecido"):
        camm_mill_estimate("xyz", 100, index_target=900)
    with pytest.raises(ValueError, match="positivos"):
        camm_mill_estimate("flot1", 100, index_target=0)
