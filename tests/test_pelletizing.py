import numpy as np
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from coreminer.api import app
from coreminer.equipments.pelletizing import (
    BallingDisc,
    BallingDiscParams,
    RollerScreen,
    RollerScreenParams,
)
from coreminer.example import pelletizing_project
from coreminer.project import simulate
from coreminer.sizing import SizeGrid
from coreminer.stream import Species, Stream

GRID = SizeGrid((16000, 12500, 9000))
SPECIES = (Species("ore", 5.0), Species("binder", 2.6))
FINES = Stream(GRID, SPECIES, np.array([[0, 0], [0, 0], [0, 0], [99.0, 1]]), 10)
DISC = BallingDisc(BallingDiscParams(d63_um=12500, uniformity=6))
SCREEN = RollerScreen(RollerScreenParams(lower_cut_um=9000, upper_cut_um=16000, sharpness=10))


def test_disc_follows_rosin_rammler_and_keeps_composition() -> None:
    out = DISC.calculate({"feed": FINES})["green_balls"]
    passing = GRID.cumulative_passing(out.solids_by_size_tph)
    assert passing[1] == pytest.approx(1 - np.exp(-1))  # 63,2% abaixo de d63
    assert out.solids_by_species_tph == pytest.approx([99, 1])
    assert out.water_tph == 10


def test_screen_conserves_each_class_and_keeps_moisture() -> None:
    feed = DISC.calculate({"feed": FINES})["green_balls"]
    out = SCREEN.calculate({"feed": feed})
    assert sum(s.solids_tph for s in out.values()) == pytest.approx(feed.solids_tph)
    assert sum(s.water_tph for s in out.values()) == pytest.approx(10)
    for stream in out.values():
        assert stream.solids_mass_fraction == pytest.approx(feed.solids_mass_fraction)


def test_screen_accepts_empty_feed_and_rejects_inverted_cuts() -> None:
    empty = Stream(GRID, SPECIES, np.zeros((4, 2)), 0)
    assert SCREEN.calculate({"feed": empty})["product"].solids_total_tph == 0
    with pytest.raises(ValidationError, match="inferior"):
        RollerScreenParams(lower_cut_um=16000, upper_cut_um=9000, sharpness=5)


def test_closed_circuit_load_matches_hand_calculation() -> None:
    project = pelletizing_project()
    result = simulate(project)
    streams = {(s.source.unit, s.source.port): s for s in result.streams}
    fresh = result.feeds[0].solids_tph
    discharge = streams["disco", "green_balls"]
    product = streams["peneira", "product"]
    # Em regime, sai o que entra; a carga do disco é fresco / fração aprovada na peneira.
    assert product.solids_tph == pytest.approx(fresh, abs=1e-5)
    grid = SizeGrid(tuple(project.apertures_um))
    species = tuple(Species(s.id, s.density_t_m3) for s in project.species)
    unit_feed = np.zeros((grid.n_classes, 2))
    unit_feed[-1] = [1, 0]
    balls = DISC.calculate({"feed": Stream(grid, species, unit_feed, 0)})["green_balls"]
    approved = SCREEN.calculate({"feed": balls})["product"].solids_total_tph
    assert discharge.solids_tph == pytest.approx(fresh / approved, abs=1e-4)
    assert product.solids_percent == pytest.approx(91, abs=0.5)


def test_api_serves_the_pelletizing_example() -> None:
    client = TestClient(app, base_url="http://127.0.0.1")
    example = client.get("/api/projects/example", params={"kind": "pelletizing"}).json()
    assert client.post("/api/simulate", json=example).status_code == 200
