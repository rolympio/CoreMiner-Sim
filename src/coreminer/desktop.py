"""Aplicativo local: serve a interface compilada e a API, e abre o navegador."""

import argparse
import mimetypes
import socket
import sys
import threading
import webbrowser
from pathlib import Path

import uvicorn
from fastapi.staticfiles import StaticFiles

from coreminer.equipment import installed_types
from coreminer.user_models import check, set_models_dir

HOST = "127.0.0.1"


def app_dir() -> Path:
    """Pasta do executável; em desenvolvimento, a raiz do repositório."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parents[2]


def web_dir() -> Path:
    bundled = getattr(sys, "_MEIPASS", None)
    return Path(bundled) / "web" if bundled else app_dir() / "web" / "dist"


def add_plugins_dir(directory: Path) -> None:
    """Plugins instalados ao lado do executável. Vão ao fim do path: não substituem o núcleo."""
    if directory.is_dir() and str(directory) not in sys.path:
        sys.path.append(str(directory))
        installed_types.cache_clear()


def free_port(preferred: int) -> int:
    for port in (preferred, 0):
        with socket.socket() as probe:
            try:
                probe.bind((HOST, port))
            except OSError:
                continue
            return int(probe.getsockname()[1])
    raise OSError("Nenhuma porta local disponível")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="CoreMinerSim")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--testar-modelo", type=Path, metavar="ARQUIVO.py")
    args = parser.parse_args(argv)
    add_plugins_dir(app_dir() / "plugins")
    if args.testar_modelo:
        try:
            print(check(args.testar_modelo))
        except Exception as error:
            raise SystemExit(f"FALHOU: {type(error).__name__}: {error}") from error
        return

    # O registro do Windows pode declarar .js como texto, e o navegador recusa o módulo.
    mimetypes.add_type("text/javascript", ".js")
    mimetypes.add_type("text/css", ".css")
    set_models_dir(app_dir() / "modelos")
    from coreminer.api import app

    site = web_dir()
    if not (site / "index.html").is_file():
        raise SystemExit(f"Interface não encontrada em {site}. Rode: npm run build --prefix web")
    app.mount("/", StaticFiles(directory=site, html=True), name="web")

    port = free_port(args.port)
    url = f"http://{HOST}:{port}/"
    print(f"CoreMiner Sim em {url}\nFeche esta janela para encerrar.", flush=True)
    if not args.no_browser:
        threading.Timer(1.5, webbrowser.open, [url]).start()
    uvicorn.run(app, host=HOST, port=port, log_level="warning")


if __name__ == "__main__":
    main()
