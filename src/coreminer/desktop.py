"""Aplicativo local: serve a interface compilada e a API e a mostra numa janela própria.

Sem janela de comandos (o executável é de interface): o que iria para o console vai para um
arquivo de registro e os erros fatais aparecem numa caixa de diálogo. `--navegador` abre no
navegador; `--no-browser` só serve (testes e uso por API).
"""

import argparse
import contextlib
import mimetypes
import os
import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path
from typing import Any

import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from coreminer.equipment import installed_types
from coreminer.user_models import check, set_models_dir

HOST = "127.0.0.1"
DEFAULT_PORT = 18400  # fixa: o navegador embutido guarda os dados da página por endereço
TITLE = "CoreMiner Sim"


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


def data_dir() -> Path:
    """Registro e dados do navegador embutido, fora da pasta de instalação (pode ser só leitura)."""
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".local" / "share")
    folder = Path(base) / "CoreMiner-Sim"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def ensure_streams() -> None:
    """Sem console (executável de interface) stdout e stderr são None: manda-os para o registro."""
    if sys.stdout is not None and sys.stderr is not None:
        return
    log = open(data_dir() / "coreminer.log", "a", encoding="utf-8", buffering=1)  # noqa: SIM115
    if sys.stdout is None:
        sys.stdout = log
    if sys.stderr is None:
        sys.stderr = log


def _windll() -> Any:
    """`ctypes.windll` (só existe no Windows); levanta AttributeError nos outros sistemas."""
    import ctypes

    return getattr(ctypes, "windll")  # noqa: B009 - o mypy de outros sistemas não conhece o atributo


def attach_parent_console() -> bool:
    """Ao rodar `CoreMinerSim.exe --testar-modelo x.py` num terminal, mostra o resultado nele (o
    executável de interface não tem console próprio)."""
    try:
        if not _windll().kernel32.AttachConsole(-1):
            return False
        sys.stdout = sys.stderr = open("CONOUT$", "w", encoding="utf-8", buffering=1)  # noqa: SIM115
    except (AttributeError, OSError):
        return False
    return True


def alert(message: str) -> None:
    """Caixa de diálogo do Windows; fora do Windows (ou sem tela) cai no registro/stderr."""
    try:
        _windll().user32.MessageBoxW(None, message, TITLE, 0x10)
    except (AttributeError, OSError, ImportError):
        print(message, file=sys.stderr, flush=True)


def serve(app: FastAPI, port: int) -> tuple[uvicorn.Server, threading.Thread]:
    """Sobe a API e a interface numa thread; volta quando o servidor está pronto."""
    server = uvicorn.Server(
        uvicorn.Config(app, host=HOST, port=port, log_level="warning", log_config=None)
    )
    thread = threading.Thread(target=server.run, name="coreminer-server", daemon=True)
    thread.start()
    for _ in range(300):
        if server.started or not thread.is_alive():
            break
        time.sleep(0.1)
    if not server.started:
        raise RuntimeError("O servidor local não iniciou.")
    return server, thread


def open_window(url: str) -> bool:
    """Janela própria (WebView2 no Windows). Falso quando não há como abri-la: o chamador cai no
    navegador. Só volta quando a janela é fechada."""
    try:
        import webview
    except ImportError:
        return False
    # Agrupa na barra de tarefas com o ícone do próprio executável, não o do Python.
    with contextlib.suppress(AttributeError, OSError):
        _windll().shell32.SetCurrentProcessExplicitAppUserModelID("CoreMiner.Sim")
    webview.settings["ALLOW_DOWNLOADS"] = True  # exportar Excel/CSV e salvar projeto
    webview.create_window(TITLE, url, width=1440, height=900, min_size=(1024, 680))
    try:
        webview.start(private_mode=False, storage_path=str(data_dir() / "webview"))
    except Exception as error:
        print(f"Janela indisponível: {type(error).__name__}: {error}", file=sys.stderr, flush=True)
        return False
    return True


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="CoreMinerSim")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--no-browser", action="store_true", help="só serve, sem janela")
    parser.add_argument(
        "--navegador", action="store_true", help="abre no navegador em vez da janela"
    )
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
    print(f"{TITLE} em {url}", flush=True)
    server, thread = serve(app, port)
    try:
        if args.no_browser:
            thread.join()
        elif args.navegador or not open_window(url):
            webbrowser.open(url)
            if getattr(sys, "frozen", False):
                alert(f"{TITLE} está aberto no navegador ({url}).\n\nClique em OK para encerrar.")
            else:
                thread.join()
    finally:
        server.should_exit = True
        thread.join(timeout=5)


def run() -> None:
    """Ponto de entrada do executável: erros viram caixa de diálogo, não console que fecha."""
    on_console = sys.stdout is not None  # versão de terminal: o erro vai para o próprio console
    if (
        not on_console
        and getattr(sys, "frozen", False)
        and {"--testar-modelo", "-h", "--help"} & set(sys.argv[1:])
    ):
        on_console = attach_parent_console()
    ensure_streams()
    try:
        main()
    except SystemExit as stop:
        if stop.code not in (None, 0) and getattr(sys, "frozen", False) and not on_console:
            alert(str(stop.code))
        raise
    except Exception as error:
        import traceback

        traceback.print_exc()
        log = data_dir() / "coreminer.log"
        alert(f"Erro inesperado: {type(error).__name__}: {error}\n\nDetalhes em {log}")
        raise SystemExit(1) from error


if __name__ == "__main__":
    run()
