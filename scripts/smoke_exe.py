"""Abre o executável empacotado e confere interface, plugins, uma simulação e um projeto."""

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


# Caso sintético dos testes; `direct` passa pelas importações da busca (scipy.optimize e
# scipy.stats.qmc) que só são usadas dentro dela. Leva de 10 a 30 s.
DESIGN = {
    "apertures_um": [1000.0, 500.0, 250.0, 125.0, 63.0],
    "species": [{"id": "minério", "density_t_m3": 3.5}],
    "feed_solids_tph": [[20.0], [25.0], [20.0], [15.0], [12.0], [8.0]],
    "feed_solids_percent": 70.0,
    "bond_wi_kwh_t": {"value": 12.0, "origin": "D"},
    "target_p80_um": 150.0,
    "search_method": "direct",
}


def get(path: str, body: Any = None, base: str = BASE, timeout: float = 30) -> bytes:
    request = urllib.request.Request(  # noqa: S310 - URL local fixa
        base + path,
        data=None if body is None else json.dumps(body).encode(),
        headers={"content-type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
        data: bytes = response.read()
    return data


def check_design(base: str = BASE) -> None:
    """Projeto inverso pela API: 200 com memória de cálculo (ok ou inviável)."""
    design = json.loads(get("/api/design/grinding", DESIGN, base, timeout=300))
    assert design["status"] in ("ok", "infeasible"), design
    assert design["memory"]["request"]["search_method"] == "direct", design["memory"]


def check_concentration(base: str = BASE) -> None:
    """Síntese pela API com o pedido mais barato: Fe acima do teto físico, recusado cedo."""
    body = {
        "apertures_um": [1000.0, 500.0, 250.0, 125.0, 63.0],
        "species": [
            {"id": "hematita", "density_t_m3": 5.26, "fe_percent": 69.9, "sio2_percent": 0},
            {"id": "quartzo", "density_t_m3": 2.65, "fe_percent": 0, "sio2_percent": 100},
        ],
        "feed_solids_tph": [[6.0, 4.0]] * 6,
        "feed_solids_percent": 60.0,
        "bond_wi_kwh_t": {"value": 12.0, "origin": "D"},
        "min_fe_percent": 70.0,
        "max_sio2_percent": 1.5,
        "product_p80_um": 105.0,
    }
    out = json.loads(get("/api/design/concentration", body, base, timeout=60))
    assert out["status"] == "infeasible_request", out
    assert out["alternatives"] == [], out
    assert out["diagnosis"], out
    assert out["memory"]["request"]["min_fe_percent"] == 70.0, out["memory"]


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
        check_design()
        check_concentration()
        print("executável OK")
    finally:
        process.kill()
        probe.unlink()


if __name__ == "__main__":
    main()
