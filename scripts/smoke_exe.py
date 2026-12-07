"""Abre o executável empacotado e confere interface, plugins e uma simulação."""

import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

BASE = "http://127.0.0.1:8765"


def get(path: str, body: Any = None) -> bytes:
    request = urllib.request.Request(  # noqa: S310 - URL local fixa
        BASE + path,
        data=None if body is None else json.dumps(body).encode(),
        headers={"content-type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310
        data: bytes = response.read()
    return data


def main() -> None:
    exe = Path(sys.argv[1]).resolve()
    assert (exe.parent / "THIRD_PARTY_LICENSES.txt").is_file(), "licenças ausentes"
    process = subprocess.Popen([str(exe), "--no-browser", "--port", "8765"])  # noqa: S603
    try:
        for _ in range(60):
            try:
                get("/api/health")
                break
            except OSError:
                time.sleep(1)
        assert b'<div id="root">' in get("/"), "interface ausente"
        assert len(json.loads(get("/api/equipment"))) >= 5, "plugins não descobertos"
        result = json.loads(get("/api/simulate", json.loads(get("/api/projects/example"))))
        assert result["global_residual_tph"] < 1e-5, result
        print("executável OK")
    finally:
        process.kill()


if __name__ == "__main__":
    main()
