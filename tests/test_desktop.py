import socket
import sys
from pathlib import Path

import pytest

from coreminer import desktop


def test_free_port_skips_a_busy_one() -> None:
    with socket.socket() as busy:
        busy.bind((desktop.HOST, 0))
        taken = busy.getsockname()[1]
        assert desktop.free_port(taken) != taken


def test_plugins_dir_goes_to_the_end_of_the_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "path", list(sys.path))
    desktop.add_plugins_dir(tmp_path / "missing")
    desktop.add_plugins_dir(tmp_path)
    desktop.add_plugins_dir(tmp_path)
    assert sys.path[-1] == str(tmp_path)
    assert sys.path.count(str(tmp_path)) == 1


def test_missing_interface_is_reported(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(desktop, "web_dir", lambda: tmp_path)
    with pytest.raises(SystemExit, match="Interface não encontrada"):
        desktop.main(["--no-browser"])


def test_streams_go_to_a_log_when_there_is_no_console(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(sys, "stdout", None)
    monkeypatch.setattr(sys, "stderr", None)
    desktop.ensure_streams()
    assert sys.stdout is not None
    print("registro de teste", flush=True)
    sys.stdout.close()
    assert "registro de teste" in (tmp_path / "CoreMiner-Sim" / "coreminer.log").read_text("utf-8")


def test_window_falls_back_when_the_embedded_browser_is_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(sys.modules, "webview", None)  # import levanta ImportError
    assert desktop.open_window("http://127.0.0.1:1/") is False


def test_server_starts_and_stops_on_a_free_port() -> None:
    import urllib.error
    import urllib.request

    from fastapi import FastAPI

    port = desktop.free_port(0)
    server, thread = desktop.serve(FastAPI(), port)
    try:
        with pytest.raises(urllib.error.HTTPError) as miss:  # 404: o servidor respondeu
            urllib.request.urlopen(f"http://{desktop.HOST}:{port}/", timeout=5)
        assert miss.value.code == 404
    finally:
        server.should_exit = True
        thread.join(timeout=5)
    assert not thread.is_alive()
