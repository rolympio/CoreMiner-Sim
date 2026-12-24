"""Planta virtual quase-estacionária: única fonte de verdade de tags.

O balanço físico vem exclusivamente de ``coreminer.project.simulate`` (solver oficial).
Atuadores e instrumentos evoluem no tempo por primeira ordem; o ruído instrumental fica
separado do estado físico (``.TRUE`` x ``.PV``). Constantes de tempo, ruídos e limites
iniciais são hipóteses classe D (AGENTS.md, regra 4): não são calibrações.
"""

from __future__ import annotations

from collections import deque
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from math import exp, isfinite
from random import Random
from threading import RLock
from typing import Any
from urllib.parse import quote

from coreminer.project import Project, SimulationResult, simulate
from coreminer.user_models import disable_user_models

WARNING = "Experimental, classe D. Não validado com dados industriais reais."
GOOD, BAD = "Good", "Bad"
MAX_WRITE_LOG = 1000

_STREAM_FIELDS = {
    "solids_tph": "t/h",
    "water_tph": "t/h",
    "solids_percent": "%",
    "pulp_density_t_m3": "t/m³",
    "p80_um": "µm",
    "fe_percent": "%",
    "sio2_percent": "%",
    "fe_recovery_percent": "%",
}


def token(value: str) -> str:
    """Escapa um nível da hierarquia; o ponto é o delimitador de ItemID/NodeId."""
    return quote(value, safe="").replace(".", "%2E")


def lag(current: float, target: float, dt: float, tau: float) -> float:
    """Primeira ordem exata para alvo constante durante o passo (``tau=0``: instantâneo)."""
    return target if tau == 0 else target + (current - target) * exp(-dt / tau)


class PlantValueError(ValueError):
    """Valor recusado; ``code`` é estável para os protocolos: type | range | fault."""

    def __init__(self, message: str, code: str) -> None:
        super().__init__(message)
        self.code = code


def finite(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise PlantValueError("Esperado número finito", "type")
    try:
        number = float(value)
    except OverflowError:  # inteiro gigante (ex.: 10**400)
        raise PlantValueError("Esperado número finito", "range") from None
    if not isfinite(number):
        raise PlantValueError("Esperado número finito", "range")
    return number


@dataclass(frozen=True)
class Settings:
    step_s: float = 1.0
    actuator_tau_s: float = 5.0
    sensor_tau_s: float = 2.0
    sensor_noise_relative: float = 0.01
    disturbance_relative: float = 0.0
    seed: int = 42

    def __post_init__(self) -> None:
        for key in (
            "step_s",
            "actuator_tau_s",
            "sensor_tau_s",
            "sensor_noise_relative",
            "disturbance_relative",
        ):
            value = finite(getattr(self, key))
            if value < 0 or (key == "step_s" and not 0.1 <= value <= 60):
                raise ValueError(f"Configuração inválida: {key}")
        if self.sensor_noise_relative > 1 or self.disturbance_relative > 1:
            raise ValueError("Ruído e perturbação relativa devem estar entre 0 e 1")
        if isinstance(self.seed, bool) or not isinstance(self.seed, int):
            raise ValueError("Semente deve ser inteira")


@dataclass(frozen=True)
class ParameterControl:
    unit: str
    field: str
    low: float
    high: float
    unit_of_measure: str = ""


@dataclass(frozen=True)
class InstrumentFault:
    """Falhas do instrumento (só afetam ``.PV``, nunca o estado físico)."""

    bias: float = 0.0
    drift_per_s: float = 0.0
    stuck: bool = False
    dropout: bool = False
    noise_abs: float = 0.0  # desvio gaussiano absoluto, somado ao relativo global
    quantum: float = 0.0  # resolução do conversor A/D (0 = sem quantização)
    delay_s: float = 0.0  # atraso de transporte do sinal medido


@dataclass(frozen=True)
class ScheduledWrite:
    """Evento agendado: escreve ``value`` no SP ``tag`` quando o relógio simulado o atingir."""

    at_s: float
    tag: str
    value: float


@dataclass(frozen=True)
class Tag:
    id: str
    unit: str
    description: str
    writable: bool = False
    low: float | None = None
    high: float | None = None


@dataclass(frozen=True)
class Sample:
    value: float | None
    quality: str
    timestamp: str
    sim_time_s: float


@dataclass(frozen=True)
class WriteRecord:
    tag: str
    value: float
    source: str
    sim_time_s: float
    timestamp: str


@dataclass
class _Control:
    base: str
    index: int
    kind: str
    field: str
    measure: str
    low: float
    high: float
    initial: float
    desired: float
    actual: float


@dataclass
class _Instrument:
    state: float
    reference: float
    held: float | None = None
    drift: float = 0.0
    past: deque[tuple[float, float]] = field(default_factory=deque)


@dataclass
class _Frozen:
    """Estado mutável da simulação que ``reset`` restaura."""

    time_s: float = 0.0
    error: str | None = None
    revision: int = 0
    log: deque[WriteRecord] = field(default_factory=lambda: deque(maxlen=MAX_WRITE_LOG))


def _now() -> str:
    return datetime.now(UTC).isoformat()


class VirtualPlant:
    """Passo fixo determinístico; leitura e escrita thread-safe.

    Só ``.SP`` é gravável. Falha do solver congela o tempo, marca as tags como ``Bad`` e exige
    ``reset`` (ou novo projeto) antes de continuar.
    """

    def __init__(
        self,
        project: Project,
        settings: Settings | None = None,
        controls: tuple[ParameterControl, ...] = (),
        faults: dict[str, InstrumentFault] | None = None,
        events: tuple[ScheduledWrite, ...] = (),
    ) -> None:
        self.settings = settings or Settings()
        self._project = project.model_copy(deep=True)
        self._control_specs = controls
        self._faults = dict(faults or {})
        self._events = tuple(sorted(events, key=lambda e: e.at_s))
        self._lock = RLock()
        self._tags: dict[str, Tag] = {}
        self._init_state()

    # ---- inicialização / reset -------------------------------------------------------------
    def _init_state(self) -> None:
        project = self._project
        self._rng = Random(self.settings.seed)  # noqa: S311 - ruído de simulação, não criptografia
        self._controls: list[_Control] = []
        self._tags.clear()
        self._samples: dict[str, Sample] = {}
        self._instruments: dict[str, _Instrument] = {}
        self._frozen = _Frozen()
        self._pending = list(self._events)
        self._last_result = self._solve(project)
        for i, feed in enumerate(project.feeds):
            base = f"Feed.{token(feed.target.unit)}.{token(feed.target.port)}"
            solids = sum(sum(row) for row in feed.solids_tph)
            if solids > 0:
                self._add_control(base + ".Solids", i, "solids", "", "t/h", 0, 2 * solids, solids)
            self._add_control(
                base + ".Water",
                i,
                "water",
                "",
                "t/h",
                0,
                max(1, 2 * feed.water_tph),
                feed.water_tph,
            )
        for spec in self._control_specs:
            index = next((i for i, unit in enumerate(project.units) if unit.id == spec.unit), None)
            if index is None or spec.field not in project.units[index].params:
                raise ValueError(f"Parâmetro operacional não encontrado: {spec.unit}.{spec.field}")
            value = finite(project.units[index].params[spec.field])
            self._add_control(
                f"Unit.{token(spec.unit)}.{token(spec.field)}",
                index,
                "parameter",
                spec.field,
                spec.unit_of_measure,
                finite(spec.low),
                finite(spec.high),
                value,
            )
        for event in self._events:
            tag = self._tags.get(event.tag)
            if tag is None or not tag.writable:
                raise ValueError(f"Evento agendado para tag não gravável: {event.tag}")
            if tag.low is None or tag.high is None or not tag.low <= event.value <= tag.high:
                raise ValueError(f"Evento agendado fora dos limites de {event.tag}")
        self._publish(self._last_result, initial=True)
        for key, fault in self._faults.items():
            if not key.endswith(".PV"):
                raise ValueError(f"Falha de instrumento só se aplica a .PV: {key}")
            if key not in self._tags:
                raise ValueError(f"Falha de instrumento para PV inexistente: {key}")
            if min(fault.noise_abs, fault.quantum, fault.delay_s) < 0:
                raise ValueError(f"Parâmetros de instrumento negativos: {key}")

    def reset(self) -> None:
        """Volta ao estado inicial do projeto (também recupera de falha do solver)."""
        with self._lock:
            log, revision = self._frozen.log, self._frozen.revision
            self._init_state()
            self._frozen.log = log
            self._frozen.revision = revision + 1  # monotônica: UA/DA republicam o estado resetado

    @staticmethod
    def _solve(project: Project) -> SimulationResult:
        # Nunca executar modelos de usuário (exec sem sandbox) no modo OPC.
        if any(unit.type.startswith("usuario.") for unit in project.units):
            raise ValueError("Modelos personalizados não permitidos no servidor OPC")
        with disable_user_models():
            return simulate(project)

    # ---- tags ------------------------------------------------------------------------------
    def _register(self, tag: Tag) -> None:
        if tag.id in self._tags:
            raise ValueError(f"Tag duplicada: {tag.id}")
        self._tags[tag.id] = tag

    def _add_control(
        self,
        base: str,
        index: int,
        kind: str,
        field_name: str,
        measure: str,
        low: float,
        high: float,
        initial: float,
    ) -> None:
        if low >= high or not low <= initial <= high:
            raise ValueError(f"Limites inválidos para {base}")
        self._register(Tag(base + ".SP", measure, "Comando do atuador", True, low, high))
        self._register(
            Tag(base + ".ACT", measure, "Valor efetivo aplicado ao solver", False, low, high)
        )
        self._controls.append(
            _Control(base, index, kind, field_name, measure, low, high, initial, initial, initial)
        )

    def _set_sample(self, tag: str, value: float | None, stamp: str, quality: str = GOOD) -> None:
        if value is None or not isfinite(value):
            value, quality = None, BAD
        self._samples[tag] = Sample(value, quality, stamp, self._frozen.time_s)

    def _signal(self, base: str, value: float | None, unit: str, stamp: str, initial: bool) -> None:
        truth, pv = base + ".TRUE", base + ".PV"
        for tag, desc in (
            (truth, "Resultado físico quase-estacionário"),
            (pv, "Medição simulada do instrumento"),
        ):
            if tag not in self._tags:
                self._register(Tag(tag, unit, desc))
        self._set_sample(truth, value, stamp)
        if value is None or not isfinite(value):
            self._set_sample(pv, None, stamp)
            return
        inst = self._instruments.get(pv)
        if inst is None:
            inst = self._instruments[pv] = _Instrument(value, abs(value))
        fault = self._faults.get(pv, InstrumentFault())
        if not initial:
            inst.state = lag(inst.state, value, self.settings.step_s, self.settings.sensor_tau_s)
            inst.drift += fault.drift_per_s * self.settings.step_s
        measured = inst.state
        if not initial:
            measured += self._rng.gauss(0, inst.reference * self.settings.sensor_noise_relative)
            measured += fault.bias + inst.drift
            if fault.noise_abs:
                measured += self._rng.gauss(0, fault.noise_abs)
        if fault.delay_s > 0:
            now = self._frozen.time_s
            inst.past.append((now, measured))
            while len(inst.past) > 1 and inst.past[1][0] <= now - fault.delay_s:
                inst.past.popleft()
            measured = inst.past[0][1]
        if fault.quantum > 0:
            measured = round(measured / fault.quantum) * fault.quantum
        if fault.stuck:
            inst.held = measured if inst.held is None else inst.held
            measured = inst.held
        else:
            inst.held = None
        if fault.dropout:
            self._set_sample(pv, None, stamp)  # qualidade Bad, nunca Good fictício
        else:
            self._set_sample(pv, measured, stamp)

    def _publish(self, result: SimulationResult, initial: bool = False) -> None:
        stamp = _now()
        if "Simulation.Time_s" not in self._tags:
            self._register(Tag("Simulation.Time_s", "s", "Relógio simulado"))
            self._register(Tag("Simulation.Residual_tph", "t/h", "Resíduo global do solver"))
        self._set_sample("Simulation.Time_s", self._frozen.time_s, stamp)
        self._set_sample("Simulation.Residual_tph", result.global_residual_tph, stamp)
        for control in self._controls:
            self._set_sample(control.base + ".SP", control.desired, stamp)
            self._set_sample(control.base + ".ACT", control.actual, stamp)
        for stream in result.streams:
            base = f"Stream.{token(stream.source.unit)}.{token(stream.source.port)}"
            for name, unit in _STREAM_FIELDS.items():
                self._signal(f"{base}.{name}", getattr(stream, name), unit, stamp, initial)
        for uid, indicators in sorted(result.unit_indicators.items()):
            for name, value in sorted(indicators.items()):
                self._signal(f"Indicator.{token(uid)}.{token(name)}", value, "", stamp, initial)
        self._frozen.revision += 1

    # ---- interface pública -----------------------------------------------------------------
    @property
    def time_s(self) -> float:
        return self._frozen.time_s

    @property
    def error(self) -> str | None:
        return self._frozen.error

    @property
    def revision(self) -> int:
        return self._frozen.revision

    def write(self, tag_id: str, value: object, source: str = "api") -> None:
        """Valida e aplica um setpoint. Levanta ``PermissionError``/``ValueError``; sem efeito
        colateral quando recusado."""
        number = finite(value)
        with self._lock:
            if self._frozen.error is not None:
                raise PlantValueError("Simulação em falha; reinicie antes de escrever", "fault")
            tag = self._tags.get(tag_id)
            if tag is None or not tag.writable:
                raise PermissionError(f"Tag não gravável: {tag_id}")
            if tag.low is None or tag.high is None or not tag.low <= number <= tag.high:
                raise PlantValueError(f"Valor fora dos limites de {tag_id}", "range")
            control = next(c for c in self._controls if c.base + ".SP" == tag_id)
            control.desired = number
            stamp = _now()
            self._set_sample(tag_id, number, stamp)
            self._frozen.log.append(WriteRecord(tag_id, number, source, self.time_s, stamp))
            self._frozen.revision += 1

    def step(self) -> None:
        with self._lock:
            if self._frozen.error is not None:
                raise RuntimeError(self._frozen.error)
            while self._pending and self._pending[0].at_s <= self.time_s:
                event = self._pending.pop(0)
                try:
                    self.write(event.tag, event.value, source="schedule")
                except (ValueError, PermissionError) as exc:
                    self.freeze(f"Evento agendado recusado ({event.tag}): {exc}")
                    raise RuntimeError(self._frozen.error) from exc
            project = self._project.model_copy(deep=True)
            effective: list[float] = []
            for control in self._controls:
                target = control.desired
                if control.kind in {"solids", "water"} and self.settings.disturbance_relative:
                    target += self._rng.gauss(
                        0, abs(control.initial) * self.settings.disturbance_relative
                    )
                    target = min(control.high, max(control.low, target))
                actual = lag(
                    control.actual, target, self.settings.step_s, self.settings.actuator_tau_s
                )
                effective.append(actual)
                if control.kind == "solids":
                    feed = project.feeds[control.index]
                    feed.solids_tph = [
                        [x * actual / control.initial for x in row] for row in feed.solids_tph
                    ]
                elif control.kind == "water":
                    project.feeds[control.index].water_tph = actual
                else:
                    project.units[control.index].params[control.field] = actual
            try:
                result = self._solve(project)
            except Exception as exc:
                self.freeze(str(exc))
                raise RuntimeError(f"Solver: {exc}") from exc
            self._frozen.time_s += self.settings.step_s
            for control, value in zip(self._controls, effective, strict=True):
                control.actual = value
            self._last_result = result
            self._publish(result)

    def freeze(self, reason: str) -> None:
        """Falha explícita: congela o tempo, marca todas as tags Bad e exige ``reset``."""
        with self._lock:
            if self._frozen.error is None:
                self._frozen.error = reason
            for tag, sample in list(self._samples.items()):
                self._samples[tag] = Sample(sample.value, BAD, sample.timestamp, sample.sim_time_s)
            self._frozen.revision += 1

    def tag_list(self) -> list[Tag]:
        with self._lock:
            return list(self._tags.values())

    def read(self, tag_id: str) -> tuple[Tag, Sample]:
        with self._lock:
            tag = self._tags.get(tag_id)
            if tag is None:
                raise KeyError(tag_id)
            sample = self._samples.get(tag_id) or Sample(None, BAD, "", self.time_s)
            return tag, sample

    def write_log(self) -> list[WriteRecord]:
        with self._lock:
            return list(self._frozen.log)

    def snapshot(self) -> dict[str, Any]:
        """Cópia consistente (sob o lock) usada por UI, UA e DA: a mesma fonte de verdade."""
        with self._lock:
            empty = Sample(None, BAD, "", self.time_s)
            return {
                "project": self._project.name,
                "warning": WARNING,
                "sim_time_s": self.time_s,
                "revision": self._frozen.revision,
                "error": self._frozen.error,
                "tags": [
                    {**asdict(tag), **asdict(self._samples.get(tag.id, empty))}
                    for tag in self._tags.values()
                ],
                "solver_warnings": list(self._last_result.warnings),
            }
