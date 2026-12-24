"""Relógio da planta virtual: Run/Pause/Step/Reset, aceleração e detecção de overrun."""

from __future__ import annotations

from collections.abc import Callable
from threading import Event, Lock, Thread
from time import monotonic
from typing import Any

from .engine import VirtualPlant

SPEED_RANGE = (0.1, 10.0)


class Runtime:
    def __init__(self, plant: VirtualPlant, speed: float = 1.0) -> None:
        self.plant = plant
        self.protocols = "Aguardando inicialização"
        self.overruns = 0
        self.max_step_ms = 0.0
        self._lock = Lock()
        self._speed = 1.0
        self.speed = speed
        self.running, self._closed = Event(), Event()
        self._worker: Thread | None = None
        self.on_step: Callable[[], None] | None = None  # amostragem de histórico (UI/CSV)

    @property
    def speed(self) -> float:
        return self._speed

    @speed.setter
    def speed(self, value: float) -> None:
        if isinstance(value, bool) or not SPEED_RANGE[0] <= value <= SPEED_RANGE[1]:
            raise ValueError("Fator de velocidade precisa estar entre 0,1 e 10")
        self._speed = float(value)

    def start(self) -> None:
        if self._worker is not None:
            return
        self._worker = Thread(target=self._loop, name="CoreMinerClock", daemon=True)
        self._worker.start()

    def _loop(self) -> None:
        while not self._closed.is_set():
            if not self.running.wait(0.05):
                continue
            period = self.plant.settings.step_s / self._speed
            started = monotonic()
            try:
                with self._lock:  # atomico com reset()/step_once()
                    if not self.running.is_set():
                        continue
                    self.plant.step()
            except RuntimeError:
                self.running.clear()  # falha do solver: tempo congelado, tags Bad
                continue
            except Exception as exc:
                self.running.clear()
                self.plant.freeze(f"Falha inesperada no relógio: {exc}")
                continue
            try:
                if self.on_step is not None:
                    self.on_step()
            except Exception as exc:
                self.running.clear()
                self.plant.freeze(f"Falha na amostragem: {exc}")
                continue
            duration = monotonic() - started
            self.max_step_ms = max(self.max_step_ms, duration * 1000)
            if duration > period:
                self.overruns += 1
            self._closed.wait(max(0.0, period - duration))

    def run(self) -> None:
        if self.plant.error:
            raise ValueError("Simulação em falha; faça reset antes de iniciar")
        self.running.set()

    def pause(self) -> None:
        self.running.clear()

    def step_once(self) -> None:
        with self._lock:
            if self.running.is_set():
                raise ValueError("Pause antes de avançar um passo")
            self.plant.step()
        if self.on_step is not None:
            self.on_step()

    def reset(self) -> None:
        self.running.clear()
        with self._lock:
            self.plant.reset()
            self.overruns = 0
            self.max_step_ms = 0.0

    def stop(self) -> None:
        self.running.clear()
        self._closed.set()
        if self._worker is not None:
            self._worker.join(timeout=10)
            self._worker = None

    def status(self) -> dict[str, Any]:
        return {
            "running": self.running.is_set(),
            "sim_time_s": self.plant.time_s,
            "speed": self._speed,
            "overruns": self.overruns,
            "max_step_ms": round(self.max_step_ms, 3),
            "error": self.plant.error,
            "protocols": self.protocols,
            "revision": self.plant.revision,
        }
