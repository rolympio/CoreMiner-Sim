from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from coreminer.plant.demo import didactic_request
from coreminer.plant.profile import RegionalProfile, apply_profile, load_profile
from coreminer.plant.study import PlantStudyRequest, run_plant_study

REAL = Path("docs/plant-design/dados/perfil_es_brasil_parcial.json")


def profile(**k: Any) -> RegionalProfile:
    base: dict[str, Any] = {
        "name": "teste", "location": "Lugar fictício", "currency": "BRL",
        "defaults": {"electricity_price_per_kwh": 0.5},
    }  # fmt: skip
    return RegionalProfile.model_validate(base | k)


def test_request_overrides_profile_and_tariff_replaces_price() -> None:
    p = profile()
    assert apply_profile(p, {})["electricity_price_per_kwh"] == 0.5
    assert apply_profile(p, {"electricity_price_per_kwh": 0.9})["electricity_price_per_kwh"] == 0.9
    merged = apply_profile(p, {"tariff": {"x": 1}})
    assert "electricity_price_per_kwh" not in merged
    assert merged["location"] == "Lugar fictício"


def test_invalid_profile_and_conflicts() -> None:
    with pytest.raises(ValueError, match="não permitidas"):
        profile(defaults={"project": {}})
    with pytest.raises(ValueError, match="câmbio"):
        apply_profile(profile(), {"currency": "USD"})
    with pytest.raises(ValueError, match="duplica"):
        apply_profile(profile(installation_in_adders=True), {"installation_factor": 0.3})
    with pytest.raises(ValidationError):
        profile(currency="BR")


def test_bundled_es_profile_runs_the_didactic_study() -> None:
    prof = load_profile(REAL)
    body = didactic_request().model_dump(mode="json")
    # um dump completo traz as chaves vazias, que prevaleceriam sobre o perfil
    for key in ("currency", "location", "installation_factor", "capex_adders", "capex_uncertainty"):
        body.pop(key, None)
    s = run_plant_study(PlantStudyRequest.model_validate(apply_profile(prof, body)))
    assert s.request.location == "Brasil, Espírito Santo"
    assert len(s.request.capex_adders) == 10
    assert s.capex_range is not None
    assert prof.pending


def test_profile_inside_the_request_fills_defaults_and_notes_pending() -> None:
    prof = load_profile(REAL).model_dump(mode="json")
    body = didactic_request().model_dump(mode="json")
    for key in ("currency", "location", "installation_factor", "capex_adders", "capex_uncertainty"):
        body.pop(key, None)
    s = run_plant_study(PlantStudyRequest.model_validate(body | {"profile": prof}))
    assert len(s.request.capex_adders) == 10
    assert s.request.profile is not None
    assert any("Perfil regional: es-brasil-parcial" in n for n in s.notes)
    again = PlantStudyRequest.model_validate(s.request.model_dump(mode="json"))
    assert len(again.capex_adders) == 10
    with pytest.raises(ValidationError, match="câmbio"):
        PlantStudyRequest.model_validate(body | {"profile": prof, "currency": "USD"})
