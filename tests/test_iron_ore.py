from typing import Any

import numpy as np
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from coreminer.api import app
from coreminer.equipments.iron_ore import (
    Crusher,
    CrusherParams,
    FlotationBank,
    FlotationParams,
    GravityParams,
    GravitySeparator,
    ScreenParams,
    Thickener,
    ThickenerParams,
    VibratingScreen,
)
from coreminer.example import iron_ore_project
from coreminer.project import simulate
from coreminer.sizing import SizeGrid
from coreminer.stream import Species, Stream

GRID = SizeGrid((1000, 500))
SPECIES = (Species("a", 4.0), Species("b", 3.0))
FEED = Stream(GRID, SPECIES, np.array([[60.0, 30], [30, 20], [10, 50]]), 100)


def test_crusher_matches_hand_calculation() -> None:
    # K1 e K2 tais que só a classe do topo é britada, por inteiro.
    params = CrusherParams(k1_um=900, k2_um=1000, k3=2.3, phi=1, gamma=1, beta=1)
    out = Crusher(params).calculate({"feed": FEED})["product"]
    # Quebra linear: filhos de >1000 µm com 50% entre 500 e 1000 e 50% abaixo de 500.
    expected = [[0, 0], [30 + 30, 20 + 15], [10 + 30, 50 + 15]]
    assert out.solids_tph == pytest.approx(np.array(expected, dtype=float))
    assert out.water_tph == 100


def test_crusher_conserves_mass_by_species_and_leaves_fines() -> None:
    params = CrusherParams(k1_um=300, k2_um=3000, k3=2.3, phi=0.4, gamma=0.8, beta=3)
    out = Crusher(params).calculate({"feed": FEED})["product"]
    assert out.solids_by_species_tph == pytest.approx(FEED.solids_by_species_tph)
    assert out.solids_by_size_tph[0] < FEED.solids_by_size_tph[0]
    with pytest.raises(ValidationError, match="K1"):
        CrusherParams(k1_um=10, k2_um=5, k3=2, phi=0.5, gamma=1, beta=2)


def test_screen_is_half_corrected_at_cut_size() -> None:
    cut = float(GRID.representative_um[1])
    screen = VibratingScreen(ScreenParams(d50_um=cut, sharpness=4, water_to_oversize=0.1))
    out = screen.calculate({"feed": FEED})
    assert out["oversize"].solids_tph[1] == pytest.approx(FEED.solids_tph[1] * (0.1 + 0.9 * 0.5))
    assert out["oversize"].water_tph == pytest.approx(10)


@pytest.mark.parametrize(("rho50", "expected"), [(4.2, 0.25), (4.0, 0.5), (3.8, 0.75)])
def test_gravity_partition_respects_ep_definition(rho50: float, expected: float) -> None:
    unit = GravitySeparator(GravityParams(rho50_t_m3=rho50, ep_t_m3=0.2, water_to_concentrate=0.3))
    out = unit.calculate({"feed": FEED})["concentrate"]
    assert out.solids_by_species_tph[0] == pytest.approx(100 * expected)


def flotation(**change: Any) -> FlotationBank:
    values: dict[str, Any] = {
        "cells": 4,
        "residence_min": 2,
        "rate_per_min": (0.5, 0),
        "water_to_froth": 0.2,
        "entrainment": 0,
    }
    return FlotationBank(FlotationParams(**{**values, **change}))


def test_flotation_tanks_in_series_and_entrainment() -> None:
    froth = flotation().calculate({"feed": FEED})["froth"]
    assert froth.solids_by_species_tph == pytest.approx([100 * (1 - 2.0**-4), 0])
    entrained = flotation(entrainment=0.5).calculate({"feed": FEED})["froth"]
    assert entrained.solids_by_species_tph[1] == pytest.approx(100 * 0.5 * 0.2)
    with pytest.raises(ValueError, match="constantes"):
        flotation(rate_per_min=(1,)).calculate({"feed": FEED})


def test_flotation_warns_on_coarse_p80_and_solids_percent() -> None:
    unit = flotation()
    # FEED tem P80 > 1000 µm e 66,7% sólidos: ambos fora da faixa usual.
    coarse_warnings = unit.warnings({"feed": FEED})
    assert any("P80" in w for w in coarse_warnings)
    assert any("% sólidos" in w for w in coarse_warnings)

    # Polpa fina (P80 < 100 µm) e 35% sólidos: sem avisos.
    fine_grid = SizeGrid((300, 150, 75, 45))
    fine_ok = Stream(
        fine_grid,
        SPECIES,
        np.array([[0.5, 0.5], [2.5, 2.5], [10, 10], [12, 12], [10, 10]], dtype=float),
        130,
    )
    assert unit.warnings({"feed": fine_ok}) == []

    # Polpa fina com P80 finito porém > 212 µm e muito diluída (< 15% sólidos).
    coarse_mid = Stream(
        fine_grid,
        SPECIES,
        np.array([[1.0, 1], [4, 4], [2, 2], [0.5, 0.5], [0.5, 0.5]], dtype=float),
        200,
    )
    mid_warnings = unit.warnings({"feed": coarse_mid})
    assert any("212 µm" in w for w in mid_warnings)
    assert any("% sólidos" in w for w in mid_warnings)


def test_thickener_hits_target_solids_or_explains_why_not() -> None:
    unit = Thickener(ThickenerParams(solids_recovery=0.9, underflow_solids_percent=75))
    out = unit.calculate({"feed": FEED})
    assert out["underflow"].solids_mass_fraction == pytest.approx(0.75)
    assert out["underflow"].water_tph + out["overflow"].water_tph == pytest.approx(100)
    dry = Stream(GRID, SPECIES, FEED.solids_tph, 1)
    with pytest.raises(ValueError, match="Água insuficiente"):
        unit.calculate({"feed": dry})


def test_iron_ore_circuit_closes_iron_balance() -> None:
    project = iron_ore_project()
    result = simulate(project)
    products = [s for s in result.streams if s.is_product]
    assert sum(s.fe_recovery_percent or 0 for s in products) == pytest.approx(100, abs=1e-4)
    head = result.feeds[0].fe_percent
    assert head is not None
    assert head == pytest.approx(0.6 * 69.9)  # 60% hematita
    best = max((s for s in products if s.solids_tph > 1), key=lambda s: s.fe_percent or 0)
    assert (best.fe_percent or 0) > head + 10
    iron = sum(s.fe_recovery_percent or 0 for s in products if (s.fe_percent or 0) > 55)
    assert 75 < iron < 97  # nem perda grosseira, nem recuperação irreal
    client = TestClient(app, base_url="http://127.0.0.1")
    example = client.get("/api/projects/example", params={"kind": "iron_ore"}).json()
    assert client.post("/api/simulate", json=example).status_code == 200
