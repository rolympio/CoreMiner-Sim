import pytest
from pydantic import ValidationError

from coreminer.plant.compare import CompareRequest, compare_variants
from coreminer.plant.demo import didactic_request


def request(metric: str = "kwh_per_t", **k: object) -> CompareRequest:
    base = didactic_request().model_dump(mode="json")
    variants = [
        {"name": "Wi 14", "overrides": {}},
        {"name": "Wi 18", "overrides": {"bond_wi_kwh_t": {"britador": 12.0, "moinho": 18.0}}},
    ]
    return CompareRequest.model_validate({"base": base, "variants": variants, "metric": metric} | k)


def test_ranks_by_specific_energy() -> None:
    low, high = compare_variants(request())
    assert low.name == "Wi 14"
    assert low.rank == 1
    assert high.rank == 2
    assert high.kwh_per_t > low.kwh_per_t
    assert low.value == low.kwh_per_t


def test_opex_metric_counts_only_informed_costs() -> None:
    # sem tarifa nem pessoal, o OPEX informado é zero: empate e ordem estável
    res = compare_variants(request("opex_per_t"))
    assert [r.opex_per_t for r in res] == [0.0, 0.0]


def test_invalid_inputs() -> None:
    with pytest.raises(ValueError, match="repetidos"):
        compare_variants(request(variants=[{"name": "a"}, {"name": "a"}]))
    with pytest.raises(ValidationError):
        request(variants=[])
