"""Linha de comando: ``python -m coreminer.virtual_plant`` (laboratório local, loopback)."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from coreminer.example import example_project
from coreminer.project import Project

from .engine import Settings, VirtualPlant
from .session import PlantSession, SessionError


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="CoreMiner Planta Virtual (PLANTA VIRTUAL / SIMULADO)"
    )
    parser.add_argument("--project", help="JSON de projeto exportado pelo CoreMiner")
    parser.add_argument("--protocol", choices=["both", "ua", "da", "engine"], default="both")
    parser.add_argument("--ua-port", type=int, default=4840)
    parser.add_argument("--step", type=float, default=1.0)
    parser.add_argument("--speed", type=float, default=1.0)
    parser.add_argument("--noise", type=float, default=0.01, help="desvio relativo da medição")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--no-run", action="store_true", help="inicia pausado")
    args = parser.parse_args(argv)
    project = (
        Project.model_validate_json(Path(args.project).read_text(encoding="utf-8"))
        if args.project
        else example_project()
    )
    settings = Settings(step_s=args.step, sensor_noise_relative=args.noise, seed=args.seed)
    session = PlantSession(
        VirtualPlant(project, settings),
        ua=args.protocol in {"both", "ua"},
        da=args.protocol in {"both", "da"},
        ua_port=args.ua_port,
        speed=args.speed,
    )
    try:
        session.start()
    except SessionError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1
    if not args.no_run:
        session.runtime.run()
    print(f"READY {session.runtime.protocols}", flush=True)
    try:
        while True:
            time.sleep(0.5)
            if session.health().get("da") == "failed":
                print("Erro: OPC DA encerrou inesperadamente", file=sys.stderr)
                return 2
    except KeyboardInterrupt:
        return 0
    finally:
        session.stop()


if __name__ == "__main__":
    raise SystemExit(main())
