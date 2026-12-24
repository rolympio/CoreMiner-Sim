import math
import time
from collections.abc import Callable

import pytest

from coreminer.example import example_project, iron_ore_project, pelletizing_project
from coreminer.project import Project, simulate
from coreminer.virtual_plant import (
    InstrumentFault,
    ParameterControl,
    Runtime,
    ScheduledWrite,
    Settings,
    VirtualPlant,
)

SP = "Feed.misturador.first.Solids.SP"
ACT = "Feed.misturador.first.Solids.ACT"
PV = "Stream.ciclone.overflow.solids_tph.PV"


def tags(plant: VirtualPlant) -> dict[str, dict[str, object]]:
    return {row["id"]: row for row in plant.snapshot()["tags"]}


def val(plant: VirtualPlant, key: str) -> float:
    value = tags(plant)[key]["value"]
    assert isinstance(value, float)
    return value


@pytest.mark.parametrize("builder", [example_project, iron_ore_project, pelletizing_project])
def test_matches_official_solver(builder: Callable[[], Project]) -> None:
    project = builder()
    result = simulate(project)
    plant = VirtualPlant(project, Settings(sensor_noise_relative=0))
    for stream in result.streams:
        key = f"Stream.{stream.source.unit}.{stream.source.port}.solids_tph.TRUE"
        assert val(plant, key) == pytest.approx(stream.solids_tph)
    plant.step()
    assert plant.time_s == 1
    assert val(plant, "Simulation.Residual_tph") == pytest.approx(result.global_residual_tph)
    assert plant.error is None


def test_step_response_and_reproducibility() -> None:
    config = Settings(step_s=1, actuator_tau_s=5, sensor_tau_s=2, seed=73)
    plants = [VirtualPlant(example_project(), config) for _ in range(2)]
    for plant in plants:
        plant.write(SP, 120)
        plant.step()
    assert val(plants[0], ACT) == pytest.approx(120 - 20 * math.exp(-1 / 5))
    assert val(plants[0], PV) == val(plants[1], PV)
    for _ in range(15):
        for plant in plants:
            plant.step()
        assert val(plants[0], PV) == val(plants[1], PV)
    assert val(plants[0], "Simulation.Residual_tph") < 1e-5


def test_steady_state_mass_closure_after_step_change() -> None:
    """Quase-estacionário: não há estoque; o fechamento é o resíduo global do solver."""
    plant = VirtualPlant(example_project(), Settings(sensor_noise_relative=0, actuator_tau_s=3))
    plant.write(SP, 140)
    for _ in range(40):
        plant.step()
        assert val(plant, "Simulation.Residual_tph") < 1e-5
    assert val(plant, ACT) == pytest.approx(140, rel=1e-4)


def test_reject_invalid_writes_without_mutating() -> None:
    plant = VirtualPlant(example_project())
    for bad in [float("nan"), float("inf"), -1, 201, True, "100"]:
        with pytest.raises(ValueError, match=r"finito|limites"):
            plant.write(SP, bad)
    with pytest.raises(PermissionError):
        plant.write(PV, 3)
    with pytest.raises(PermissionError):
        plant.write("Nao.existe", 3)
    assert val(plant, SP) == 100
    assert plant.write_log() == []


def test_write_is_audited_with_source() -> None:
    plant = VirtualPlant(example_project())
    plant.write(SP, 110, source="ua")
    plant.write(SP, 120, source="da")
    log = plant.write_log()
    assert [(r.tag, r.value, r.source) for r in log] == [(SP, 110, "ua"), (SP, 120, "da")]


def test_instrument_noise_does_not_change_physical_balance() -> None:
    a = VirtualPlant(example_project(), Settings(sensor_noise_relative=0))
    b = VirtualPlant(example_project(), Settings(sensor_noise_relative=0.2))
    a.step()
    b.step()
    truth = "Stream.ciclone.overflow.solids_tph.TRUE"
    assert val(a, truth) == val(b, truth)
    assert val(a, PV) != val(b, PV)


def test_instrument_faults_only_affect_pv() -> None:
    faults = {PV: InstrumentFault(bias=5.0, dropout=False)}
    plant = VirtualPlant(example_project(), Settings(sensor_noise_relative=0), faults=faults)
    for _ in range(30):
        plant.step()
    truth = val(plant, "Stream.ciclone.overflow.solids_tph.TRUE")
    assert val(plant, PV) == pytest.approx(truth + 5.0, rel=1e-3)

    drop = VirtualPlant(example_project(), faults={PV: InstrumentFault(dropout=True)})
    drop.step()
    row = tags(drop)[PV]
    assert row["quality"] == "Bad"
    assert row["value"] is None


def test_scheduled_write_applies_at_simulated_time() -> None:
    plant = VirtualPlant(example_project(), events=(ScheduledWrite(3, SP, 150),))
    for _ in range(3):
        plant.step()
    assert val(plant, SP) == 100
    plant.step()
    assert val(plant, SP) == 150
    assert plant.write_log()[0].source == "schedule"


def test_invalid_event_or_fault_rejected() -> None:
    with pytest.raises(ValueError, match="não gravável"):
        VirtualPlant(example_project(), events=(ScheduledWrite(1, PV, 1),))
    with pytest.raises(ValueError, match="só se aplica"):
        VirtualPlant(example_project(), faults={SP: InstrumentFault()})


def test_user_models_are_rejected() -> None:
    project = example_project()
    project.units[0].type = "usuario.unsafe"
    with pytest.raises(ValueError, match="personalizados"):
        VirtualPlant(project)


def test_invalid_control_mapping_rejected() -> None:
    with pytest.raises(ValueError, match="não encontrado"):
        VirtualPlant(example_project(), controls=(ParameterControl("moinho", "missing", 0, 1),))


def test_solver_failure_freezes_time_marks_bad_and_reset_recovers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    plant = VirtualPlant(example_project())
    plant.step()
    good_time = plant.time_s

    def boom(_: Project) -> None:
        raise ValueError("falha injetada")

    monkeypatch.setattr(VirtualPlant, "_solve", staticmethod(boom))
    with pytest.raises(RuntimeError, match="falha injetada"):
        plant.step()
    assert plant.time_s == good_time
    assert plant.error
    assert {r["quality"] for r in tags(plant).values()} == {"Bad"}
    with pytest.raises(ValueError, match="em falha"):
        plant.write(SP, 110)
    monkeypatch.undo()
    plant.reset()
    assert plant.error is None
    assert plant.time_s == 0
    assert tags(plant)[SP]["quality"] == "Good"
    plant.step()


def test_runtime_clock_pause_step_reset_and_speed() -> None:
    plant = VirtualPlant(example_project(), Settings(step_s=0.1, sensor_noise_relative=0))
    runtime = Runtime(plant, speed=10)
    runtime.start()
    try:
        runtime.run()
        deadline = time.monotonic() + 15
        while plant.time_s < 1.0 and time.monotonic() < deadline:
            time.sleep(0.02)
        assert plant.time_s >= 1.0
        runtime.pause()
        time.sleep(0.2)
        frozen = plant.time_s
        time.sleep(0.2)
        assert plant.time_s == frozen
        runtime.step_once()
        assert plant.time_s == pytest.approx(frozen + 0.1)
        runtime.reset()
        assert plant.time_s == 0
        assert not runtime.running.is_set()
        with pytest.raises(ValueError, match="velocidade"):
            runtime.speed = 11
    finally:
        runtime.stop()


def test_instrument_quantization_delay_and_absolute_noise() -> None:
    truth = "Stream.ciclone.overflow.solids_tph.TRUE"
    fault = InstrumentFault(quantum=0.5, delay_s=3.0, noise_abs=0.0)
    plant = VirtualPlant(
        example_project(), Settings(sensor_noise_relative=0, sensor_tau_s=0), faults={PV: fault}
    )
    plant.write(SP, 140)
    for _ in range(3):
        plant.step()
    # com atraso de 3 s o PV ainda mostra o passado; o estado físico já mudou
    assert val(plant, truth) > val(plant, PV)
    for _ in range(40):
        plant.step()
    pv = val(plant, PV)
    assert pv / 0.5 == pytest.approx(round(pv / 0.5))  # múltiplo da resolução
    noisy = VirtualPlant(
        example_project(),
        Settings(sensor_noise_relative=0, seed=3),
        faults={PV: InstrumentFault(noise_abs=2.0)},
    )
    reference = VirtualPlant(example_project(), Settings(sensor_noise_relative=0))
    noisy.step()
    reference.step()
    assert val(noisy, PV) != val(reference, PV)
    assert val(noisy, truth) == val(reference, truth)  # ruído jamais altera o balanço físico
    with pytest.raises(ValueError, match="negativos"):
        VirtualPlant(example_project(), faults={PV: InstrumentFault(quantum=-1)})


def test_level_names_with_dots_and_accents_are_escaped_not_split() -> None:
    from coreminer.virtual_plant.engine import token

    assert token("moinho.1") == "moinho%2E1"  # o ponto é o delimitador de NodeId/ItemID
    assert "." not in token("a.b.c")
    plant = VirtualPlant(example_project())
    ids = [t.id for t in plant.tag_list() if t.id.startswith("Indicator.")]
    assert ids
    assert all(i.split(".")[0] == "Indicator" and len(i.split(".")) == 4 for i in ids)


def test_scheduled_event_out_of_range_is_rejected_at_construction() -> None:
    with pytest.raises(ValueError, match="fora dos limites"):
        VirtualPlant(example_project(), events=(ScheduledWrite(1, SP, 9999),))


def test_unknown_pv_fault_rejected() -> None:
    with pytest.raises(ValueError, match="inexistente"):
        VirtualPlant(example_project(), faults={"Stream.x.y.solids_tph.PV": InstrumentFault()})


def test_huge_integer_is_range_error_not_crash() -> None:
    plant = VirtualPlant(example_project())
    with pytest.raises(ValueError, match="finito"):
        plant.write(SP, 10**400)


def test_revision_is_monotonic_across_reset() -> None:
    plant = VirtualPlant(example_project())
    seen = [plant.revision]
    plant.step()
    seen.append(plant.revision)
    plant.reset()
    seen.append(plant.revision)
    plant.step()
    seen.append(plant.revision)
    assert seen == sorted(set(seen))


def test_unexpected_clock_failure_is_explicit_not_silent(monkeypatch: pytest.MonkeyPatch) -> None:
    plant = VirtualPlant(example_project(), Settings(step_s=0.1))
    runtime = Runtime(plant, speed=10)

    def boom() -> None:
        raise OSError("falha de amostragem injetada")

    runtime.on_step = boom
    runtime.start()
    try:
        runtime.run()
        deadline = time.monotonic() + 10
        while plant.error is None and time.monotonic() < deadline:
            time.sleep(0.02)
        assert plant.error is not None
        assert "amostragem" in plant.error
        assert not runtime.running.is_set()
        assert {r["quality"] for r in tags(plant).values()} == {"Bad"}
    finally:
        runtime.stop()


def test_reset_during_run_never_leaves_partial_step() -> None:
    plant = VirtualPlant(example_project(), Settings(step_s=0.1))
    runtime = Runtime(plant, speed=10)
    runtime.start()
    try:
        for _ in range(8):
            runtime.run()
            time.sleep(0.05)
            runtime.reset()
            assert plant.time_s == 0
            assert not runtime.running.is_set()
    finally:
        runtime.stop()
