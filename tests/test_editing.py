import numpy as np
import pytest
from pydantic import ValidationError

from coreminer.equipments.basic import Mixer, MixerParams
from coreminer.equipments.custom import CustomParams, CustomSeparator
from coreminer.equipments.iron_ore import FlotationBank, FlotationParams
from coreminer.equipments.plant import FlotationLines
from coreminer.example import iron_ore_project
from coreminer.project import Project, simulate
from coreminer.sizing import SizeGrid
from coreminer.stream import Species, Stream

GRID = SizeGrid((200, 100))
SPECIES = (Species("a", 5.0), Species("b", 2.65))
FEED = Stream(GRID, SPECIES, np.array([[10.0, 10], [20, 20], [30, 30]]), 100)
BANK = {
    "cells": 4,
    "residence_min": 2,
    "rate_per_min": (0.2, 0.5),
    "water_to_froth": 0.2,
    "entrainment": 0,
}


def test_mixer_takes_the_chosen_number_of_inputs() -> None:
    mixer = Mixer(MixerParams(n_inputs=3))
    assert mixer.inputs == ("first", "second", "input_3")
    out = mixer.calculate(dict.fromkeys(mixer.inputs, FEED))
    assert out["product"].solids_total_tph == pytest.approx(360)
    assert Mixer(MixerParams()).inputs == ("first", "second")


def test_custom_equipment_has_user_defined_outputs() -> None:
    unit = CustomSeparator(
        CustomParams(
            output_names=("fino", "meio", "grosso"),
            recovery=((0.5, 0.1), (0.3, 0.2), (0.2, 0.7)),
            water=(0.6, 0.3, 0.1),
        )
    )
    out = unit.calculate({"feed": FEED})
    assert list(out) == ["fino", "meio", "grosso"]
    assert out["grosso"].solids_by_species_tph == pytest.approx([12, 42])


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"output_names": ("x", "x")}, "repetidos"),
        ({"water": (0.5,)}, "Informe"),
        ({"recovery": ((0.5,), (0.4, 0.5))}, "mesmo tamanho"),
        ({"recovery": ((0.5,), (0.4,))}, "somar 1 entre"),
        ({"water": (0.5, 0.4)}, "água devem somar"),
    ],
)
def test_custom_equipment_must_close_the_balance(change: dict[str, object], message: str) -> None:
    values = {**CustomSeparator.example_params(3), **change}
    with pytest.raises(ValidationError, match=message):
        CustomParams.model_validate(values)


def test_cell_volume_sets_residence_time() -> None:
    volume = 10.0
    bank = FlotationBank(FlotationParams(**BANK, cell_volume_m3=volume, gas_holdup=0.1))
    flow_m3_min = (60 / 5.0 + 60 / 2.65 + 100) / 60
    tau = volume * 0.9 / flow_m3_min
    expected = 60 * (1 - (1 + 0.2 * tau) ** -4)
    out = bank.calculate({"feed": FEED})["froth"]
    assert out.solids_by_species_tph[0] == pytest.approx(expected)


def test_more_flotation_lines_now_raise_recovery() -> None:
    def froth(lines: int) -> float:
        params = FlotationLines.Params.model_validate(
            {**BANK, "cell_volume_m3": 5, "units_in_parallel": lines}
        )
        out = FlotationLines(params).calculate({"feed": FEED})["froth"]
        return out.solids_total_tph

    assert froth(3) > froth(1)


def test_iron_ore_example_makes_pellet_feed() -> None:
    result = simulate(iron_ore_project())
    streams = {(s.source.unit, s.source.port): s for s in result.streams}
    cake = streams["filtro", "underflow"]
    assert cake.solids_percent == pytest.approx(90)
    assert 66 < (cake.fe_percent or 0) < 69.5
    assert (cake.sio2_percent or 100) < 3
    assert 75 < (cake.fe_recovery_percent or 0) < 92


def test_appearance_is_stored_and_does_not_change_results() -> None:
    data = iron_ore_project().model_dump()
    plain = simulate(Project.model_validate(data))
    data["units"][0]["appearance"] = {"icon": "hpgr", "color": "#ff8800", "flipped": True}
    assert simulate(Project.model_validate(data)) == plain
    data["units"][0]["appearance"]["color"] = "url(x)"
    with pytest.raises(ValidationError):
        Project.model_validate(data)


def test_single_recovery_column_applies_to_every_species() -> None:
    unit = CustomSeparator(CustomParams.model_validate(CustomSeparator.example_params(3)))
    assert unit.calculate({"feed": FEED})["out_1"].solids_tph == pytest.approx(FEED.solids_tph / 2)
    three = {**CustomSeparator.example_params(3), "recovery": [[1, 1, 1], [0, 0, 0]]}
    with pytest.raises(ValueError, match="colunas"):
        CustomSeparator(CustomParams.model_validate(three)).calculate({"feed": FEED})
