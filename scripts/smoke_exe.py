"""Abre o executável empacotado e confere interface, plugins e uma simulação."""

import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

BASE = "http://127.0.0.1:8765"
PROBE = """
import csv, statistics
import numpy as np
from scipy import special

SAIDAS = ["overflow", "underflow"]

def calcular(entradas, p):
    feed = entradas["feed"]
    fracao = special.expit(np.log10(feed["tamanhos_um"]) - 2)[:, None]
    under = feed["solidos"] * fracao
    return {"underflow": (under, 0.2 * feed["agua"]),
            "overflow": (feed["solidos"] - under, 0.8 * feed["agua"])}
"""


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
    # Importa módulos que o núcleo não usa: prova o que o modelo enxerga no pacote.
    probe = exe.parent / "modelos" / "smoke_probe.py"
    probe.parent.mkdir(exist_ok=True)
    probe.write_text(PROBE, encoding="utf-8")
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
        status = json.loads(get("/api/user-models"))
        assert not status["errors"], status
        project = json.loads(get("/api/projects/example"))
        next(u for u in project["units"] if u["id"] == "ciclone").update(
            type="usuario.smoke_probe", params={}
        )
        result = json.loads(get("/api/simulate", project))
        assert result["global_residual_tph"] < 1e-5, result
        print("executável OK")
    finally:
        process.kill()
        probe.unlink()


if __name__ == "__main__":
    main()
