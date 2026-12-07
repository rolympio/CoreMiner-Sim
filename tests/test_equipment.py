import numpy as np
import pytest
from pydantic import Field, ValidationError

from coreminer.equipment import Equipment, EquipmentParams, load_equipment_types
from coreminer.equipments.basic import Mixer, Splitter
from coreminer.sizing import SizeGrid
from coreminer.stream import Species, Stream

FEED = Stream(SizeGrid((200, 100)), (Species("ore", 3.0),), np.array([[10.0], [20], [30]]), 40)


def test_builtins_are_discovered_through_entry_points() -> None:
    types = load_equipment_types()
    assert types["core.mixer"] is Mixer
    assert types["core.splitter"] is Splitter


def test_splitter_conserves_mass() -> None:
    out = Splitter(Splitter.Params(fraction_to_first=0.25)).calculate({"feed": FEED})
    assert out["first"].solids_tph == pytest.approx(0.25 * FEED.solids_tph)
    assert out["first"].water_tph + out["second"].water_tph == pytest.approx(40)


def test_mixer_adds_inputs() -> None:
    out = Mixer(Mixer.Params()).calculate({"first": FEED, "second": FEED})
    assert out["product"].solids_total_tph == 120


@pytest.mark.parametrize("bad", [{"fraction_to_first": 1.5}, {"fraction_to_first": 0.5, "x": 1}])
def test_params_are_validated(bad: dict[str, float]) -> None:
    with pytest.raises(ValidationError):
        Splitter.Params.model_validate(bad)


def test_missing_input_port_is_rejected() -> None:
    with pytest.raises(ValueError, match="portas"):
        Mixer(Mixer.Params()).calculate({"first": FEED})


@pytest.mark.parametrize(("loaded", "error"), [([object], TypeError), ([Mixer, Mixer], ValueError)])
def test_broken_or_duplicated_plugin_is_an_error(
    monkeypatch: pytest.MonkeyPatch, loaded: list[type], error: type[Exception]
) -> None:
    class Entry:
        name = "bad"

        def __init__(self, target: type) -> None:
            self.target = target

        def load(self) -> type:
            return self.target

    monkeypatch.setattr(
        "coreminer.equipment.entry_points", lambda group: [Entry(t) for t in loaded]
    )
    with pytest.raises(error):
        load_equipment_types()


class NoUnitParams(EquipmentParams):
    x: float = Field(description="sem unidade")


class NoUnit(Mixer):
    type_id = "test.no_unit"
    Params = NoUnitParams  # type: ignore[assignment]


def test_plugin_parameter_without_unit_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    class Entry:
        name = "no_unit"

        def load(self) -> type:
            return NoUnit

    monkeypatch.setattr("coreminer.equipment.entry_points", lambda group: [Entry()])
    with pytest.raises(ValueError, match="unit"):
        load_equipment_types()


@pytest.mark.parametrize(
    ("outputs", "message"),
    [
        ({"wrong": FEED}, "portas"),
        ({"product": Stream(FEED.grid, (Species("other", 2.0),), FEED.solids_tph, 0)}, "base"),
    ],
)
def test_plugin_output_is_validated(outputs: dict[str, Stream], message: str) -> None:
    class Bad(Mixer):
        def _calculate(self, inputs: object) -> dict[str, Stream]:
            return outputs

    bad: Equipment[EquipmentParams] = Bad(Mixer.Params())  # type: ignore[assignment]
    with pytest.raises(ValueError, match=message):
        bad.calculate({"first": FEED, "second": FEED})
