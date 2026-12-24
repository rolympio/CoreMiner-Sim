"""Sessão da planta virtual: runtime + IPC + servidor UA + processo OPC DA nativo.

Início dual atômico: se um protocolo exigido não ficar pronto, tudo é encerrado e a falha é
explícita (nunca "pronto" parcial). O stop encerra relógio, UA, DA e IPC sem processos ou
portas órfãs.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from threading import Thread
from typing import Any

from .engine import VirtualPlant
from .ipc import IpcServer
from .runtime import Runtime

DA_READY = "COREMINER_DA_READY"
DA_EXE_ENV = "COREMINER_DA_EXE"


def discovery_file() -> Path:
    """Arquivo do usuário atual (LOCALAPPDATA é privado) p/ ativação COM por clientes DA."""
    base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share")
    return base / "CoreMiner" / "VirtualPlant" / "ipc.json"


class SessionError(RuntimeError):
    pass


class _UaThread:
    """O servidor asyncua vive em um event loop próprio, fora do loop da aplicação."""

    def __init__(self, factory: Callable[[], Any]) -> None:
        self._factory = factory
        self.server: Any = None
        self._loop = asyncio.new_event_loop()
        self._thread = Thread(target=self._loop.run_forever, name="CoreMinerUA", daemon=True)

    def start(self, timeout: float = 30) -> None:
        self._thread.start()

        async def boot() -> None:
            self.server = self._factory()
            await self.server.start()

        try:
            asyncio.run_coroutine_threadsafe(boot(), self._loop).result(timeout)
        except Exception:
            self.stop()
            raise

    def stop(self) -> None:
        if self.server is not None:
            with contextlib.suppress(Exception):
                asyncio.run_coroutine_threadsafe(self.server.stop(), self._loop).result(15)
            self.server = None
        self._loop.call_soon_threadsafe(self._loop.stop)
        self._thread.join(timeout=10)
        if not self._loop.is_running():
            self._loop.close()


def find_da_exe() -> Path | None:
    candidates = [os.environ.get(DA_EXE_ENV, "")]
    here = Path(sys.executable).resolve().parent
    candidates += [str(here / "CoreMiner.OpcDa.exe"), str(here / "opcda" / "CoreMiner.OpcDa.exe")]
    program_files = os.environ.get("PROGRAMW6432") or os.environ.get("PROGRAMFILES", "")
    if program_files:
        candidates.append(str(Path(program_files) / "CoreMiner" / "opcda" / "CoreMiner.OpcDa.exe"))
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return Path(candidate).resolve()
    return None


class PlantSession:
    def __init__(
        self,
        plant: VirtualPlant,
        *,
        ua: bool = True,
        da: bool = True,
        ua_port: int = 4840,
        speed: float = 1.0,
        da_exe: Path | None = None,
    ) -> None:
        self.plant = plant
        self.runtime = Runtime(plant, speed)
        self.ipc = IpcServer(self.runtime)
        self.want_ua, self.want_da, self.ua_port = ua, da, ua_port
        self.da_exe = da_exe
        self._ua: _UaThread | None = None
        self._da: subprocess.Popen[str] | None = None
        self.state = {"ua": "off", "da": "off"}
        self.started = False

    # ---- ciclo de vida ---------------------------------------------------------------------
    def start(self) -> None:
        if self.started:
            raise SessionError("Sessão já iniciada")
        self.ipc.start()
        self.runtime.start()
        try:
            if self.want_ua:
                self._start_ua()
            if self.want_da:
                self._start_da()
        except Exception as exc:
            self.stop()
            raise SessionError(f"Início abortado, nenhum servidor ficou ativo: {exc}") from exc
        names = [n for n, on in (("UA", self.want_ua), ("DA", self.want_da)) if on]
        self.runtime.protocols = " + ".join(names) if names else "Somente motor temporal"
        self.started = True

    def _start_ua(self) -> None:
        from .opc_ua import UaPlantServer

        self.state["ua"] = "starting"
        self._ua = _UaThread(lambda: UaPlantServer(self.plant, self.ua_port))
        self._ua.start()
        self.state["ua"] = "ready"

    def _start_da(self) -> None:
        exe = self.da_exe or find_da_exe()
        if sys.platform != "win32" or exe is None:
            self.state["da"] = "unavailable"
            raise SessionError(
                "OPC DA nativo requer Windows e CoreMiner.OpcDa.exe instalado "
                f"(defina {DA_EXE_ENV} ou use o instalador)"
            )
        self.state["da"] = "starting"
        info = discovery_file()
        info.parent.mkdir(parents=True, exist_ok=True)
        info.write_text(
            json.dumps({"url": self.ipc.url, "token": self.ipc.token, "pid": os.getpid()}),
            encoding="utf-8",
        )
        env = {
            **os.environ,
            "COREMINER_IPC_URL": self.ipc.url,
            "COREMINER_IPC_TOKEN": self.ipc.token,
        }
        process = subprocess.Popen(  # noqa: S603 - executável do próprio produto
            [str(exe)],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        self._da = process
        ready: list[bool] = []
        tail: list[str] = []

        def drain() -> None:
            if process.stdout is None:
                return
            for line in process.stdout:
                if line.strip() == DA_READY:
                    ready.append(True)
                else:
                    tail.append(line.rstrip())
                    del tail[:-20]

        Thread(target=drain, name="CoreMinerDAOut", daemon=True).start()
        import time

        deadline = time.monotonic() + 30
        while time.monotonic() < deadline and not ready and process.poll() is None:
            time.sleep(0.05)
        if not ready:
            self.state["da"] = "failed"
            detail = " | ".join(tail[-5:])
            raise SessionError(
                f"Servidor DA não confirmou prontidão (código {process.poll()}): {detail}"
            )
        self.state["da"] = "ready"

    def health(self) -> dict[str, str]:
        """Estado por protocolo; DA que morreu depois do início é reportado como failed."""
        if self._da is not None and self._da.poll() is not None and self.state["da"] == "ready":
            self.state["da"] = "failed"
        return dict(self.state)

    def stop(self) -> None:
        self.runtime.stop()
        if self._ua is not None:
            self._ua.stop()
            self._ua = None
        if self.state["ua"] != "off":
            self.state["ua"] = "off"
        with contextlib.suppress(Exception):
            self.ipc.stop()  # o DA detecta a perda do IPC e encerra sozinho (COM limpo)
        if self._da is not None:
            if self._da.poll() is None:
                try:
                    self._da.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    self._da.terminate()
                    try:
                        self._da.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        self._da.kill()
                        self._da.wait(timeout=5)
            self._da = None
            self.state["da"] = "off"
        discovery_file().unlink(missing_ok=True)
        self.started = False
