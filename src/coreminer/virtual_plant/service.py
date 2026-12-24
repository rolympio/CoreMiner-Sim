"""Serviço único da aba Planta Virtual: uma sessão por processo, mesma fonte para UI/UA/DA."""

from __future__ import annotations

import csv
import io
from collections import deque
from threading import RLock
from typing import Any

from coreminer.project import Project

from .config import VirtualPlantConfig, build_plant
from .engine import WARNING
from .protocols import DA_PROGID, NAMESPACE_URI, UA_NS_INDEX, endpoint
from .session import PlantSession, SessionError

HISTORY_POINTS = 1200
ACTIONS = {"run", "pause", "step", "reset", "stop"}


def _group(tag_id: str) -> str:
    return tag_id.split(".", 1)[0]


class PlantService:
    def __init__(self) -> None:
        self._lock = RLock()
        self._session: PlantSession | None = None
        self._config: VirtualPlantConfig | None = None
        self._history: deque[tuple[float, dict[str, float]]] = deque(maxlen=HISTORY_POINTS)

    # ---- sessão ----------------------------------------------------------------------------
    def create(self, project: Project, config: VirtualPlantConfig) -> dict[str, Any]:
        with self._lock:
            self._stop_locked()
            plant = build_plant(project, config)
            session = PlantSession(
                plant, ua=config.ua, da=config.da, ua_port=config.ua_port, speed=config.speed
            )
            self._history.clear()
            session.runtime.on_step = self._sample
            session.start()  # SessionError => nada ficou ativo
            self._session, self._config = session, config
            self._sample()
            return self.status()

    def _require(self) -> PlantSession:
        if self._session is None:
            raise SessionError("Nenhuma sessão da planta virtual ativa")
        return self._session

    def _sample(self) -> None:
        session = self._session
        if session is None:
            return
        snapshot = session.plant.snapshot()
        values = {
            row["id"]: row["value"]
            for row in snapshot["tags"]
            if row["value"] is not None and row["quality"] == "Good"
        }
        self._history.append((snapshot["sim_time_s"], values))

    def control(self, action: str, speed: float | None = None) -> dict[str, Any]:
        if action not in ACTIONS:
            raise ValueError(f"Ação desconhecida: {action}")
        with self._lock:
            if action == "stop":
                self._stop_locked()
                return self.status()
            session = self._require()
            if speed is not None:
                session.runtime.speed = speed
            runtime = session.runtime
            if action == "run":
                runtime.run()
            elif action == "pause":
                runtime.pause()
            elif action == "step":
                runtime.step_once()
            elif action == "reset":
                runtime.reset()
                self._history.clear()
                self._sample()
            return self.status()

    def _stop_locked(self) -> None:
        if self._session is not None:
            self._session.stop()
            self._session = None

    def shutdown(self) -> None:
        with self._lock:
            self._stop_locked()

    # ---- leitura / escrita -----------------------------------------------------------------
    def status(self) -> dict[str, Any]:
        with self._lock:
            session = self._session
            base: dict[str, Any] = {
                "warning": WARNING,
                "banner": "PLANTA VIRTUAL / SIMULADO",
                "active": session is not None,
            }
            if session is None:
                return {**base, "state": {"ua": "off", "da": "off"}}
            status = session.runtime.status()
            ua_url = endpoint("127.0.0.1", session.ua_port) if session.want_ua else None
            return {
                **base,
                **status,
                "state": session.health(),
                "ua_endpoint": ua_url,
                "ua_namespace": NAMESPACE_URI,
                "da_progid": DA_PROGID if session.want_da else None,
                "solver_warnings": session.plant.snapshot()["solver_warnings"],
            }

    def tags(
        self, query: str = "", group: str = "", writable: bool | None = None
    ) -> list[dict[str, Any]]:
        session = self._require()
        needle = query.casefold()
        rows = []
        for row in session.plant.snapshot()["tags"]:
            tag_id = row["id"]
            if (
                needle
                and needle not in tag_id.casefold()
                and needle not in row["description"].casefold()
            ):
                continue
            if group and _group(tag_id) != group:
                continue
            if writable is not None and row["writable"] != writable:
                continue
            rows.append(
                {
                    **row,
                    "group": _group(tag_id),
                    "ua_nodeid": f"ns={UA_NS_INDEX};s={tag_id}",
                    "da_itemid": tag_id,
                }
            )
        return rows

    def write(self, tag_id: str, value: float) -> None:
        self._require().plant.write(tag_id, value, source="ui")

    def history(self, tags: list[str], points: int = 600) -> dict[str, Any]:
        self._require()
        with self._lock:
            window = list(self._history)[-max(1, min(points, HISTORY_POINTS)) :]
        return {
            "time_s": [t for t, _ in window],
            "series": {tag: [values.get(tag) for _, values in window] for tag in tags},
        }

    def write_log(self) -> list[dict[str, Any]]:
        return [
            {
                "tag": r.tag,
                "value": r.value,
                "source": r.source,
                "sim_time_s": r.sim_time_s,
                "timestamp": r.timestamp,
            }
            for r in self._require().plant.write_log()
        ]

    def export_csv(self, history: bool = False, tags: list[str] | None = None) -> str:
        session = self._require()
        out = io.StringIO()
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["# PLANTA VIRTUAL / SIMULADO — " + WARNING])
        if history:
            known = {row["id"] for row in session.plant.snapshot()["tags"]}
            names = tags or sorted(known)
            unknown = [n for n in names if n not in known]
            if unknown:
                raise ValueError(f"Tags desconhecidas: {unknown[:3]}")
            writer.writerow(["sim_time_s", *names])
            with self._lock:
                window = list(self._history)
            for time_s, values in window:
                writer.writerow(
                    [time_s, *("" if values.get(n) is None else values[n] for n in names)]
                )
        else:
            writer.writerow(
                [
                    "id",
                    "value",
                    "unit",
                    "quality",
                    "timestamp",
                    "sim_time_s",
                    "writable",
                    "low",
                    "high",
                    "ua_nodeid",
                    "da_itemid",
                    "description",
                ]
            )
            for row in self.tags():
                writer.writerow(
                    [
                        row["id"],
                        row["value"],
                        row["unit"],
                        row["quality"],
                        row["timestamp"],
                        row["sim_time_s"],
                        row["writable"],
                        row["low"],
                        row["high"],
                        row["ua_nodeid"],
                        row["da_itemid"],
                        row["description"],
                    ]
                )
        return out.getvalue()


SERVICE = PlantService()
