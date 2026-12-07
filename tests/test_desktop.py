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
