"""Verificador real de comunicação MCP e execução do solver oficial CoreMiner-Sim.

Testa o transporte `stdio` via subprocesso real (`python -m coreminer.cli mcp`)
e o transporte `Streamable HTTP` (`POST /mcp`), executando `initialize`,
`tools/list` e `run_simulation` sobre `example_project()`.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from coreminer.api import app
from coreminer.example import example_project


def run_verification() -> dict[str, Any]:
    proj = example_project().model_dump(mode="json")

    # 1. Subprocesso real stdio (OS pipe)
    stdin_payload = (
        "\n".join(
            [
                json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}),
                json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
                json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}),
                json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": 3,
                        "method": "tools/call",
                        "params": {"name": "run_simulation", "arguments": {"project": proj}},
                    }
                ),
            ]
        )
        + "\n"
    )
    proc = subprocess.run(
        [sys.executable, "-m", "coreminer.cli", "mcp"],
        input=stdin_payload,
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )
    stdio_msgs = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
    stdio_sim = stdio_msgs[2]["result"]["structuredContent"]["result"]
    stdio_p80 = stdio_sim["streams"][-1]["p80_um"]

    # 2. Streamable HTTP local (POST /mcp)
    client = TestClient(app, base_url="http://127.0.0.1")
    http_list = client.post(
        "/mcp", json={"jsonrpc": "2.0", "id": 10, "method": "tools/list", "params": {}}
    )
    http_sim_resp = client.post(
        "/mcp",
        json={
            "jsonrpc": "2.0",
            "id": 11,
            "method": "tools/call",
            "params": {"name": "run_simulation", "arguments": {"project": proj}},
        },
    )
    http_sim = http_sim_resp.json()["result"]["structuredContent"]["result"]
    http_p80 = http_sim["streams"][-1]["p80_um"]

    diff = abs(stdio_p80 - http_p80)
    return {
        "protocol_version": stdio_msgs[0]["result"]["protocolVersion"],
        "server_info": stdio_msgs[0]["result"]["serverInfo"],
        "stdio_tools_count": len(stdio_msgs[1]["result"]["tools"]),
        "http_tools_count": len(http_list.json()["result"]["tools"]),
        "stdio_iterations": stdio_sim["iterations"],
        "stdio_residual_tph": stdio_sim["global_residual_tph"],
        "stdio_product_p80_um": round(stdio_p80, 6),
        "http_product_p80_um": round(http_p80, 6),
        "stdio_vs_http_abs_diff_um": diff,
        "all_passed": diff < 1e-12 and stdio_sim["global_residual_tph"] < 1e-8,
    }


def main() -> int:
    result = run_verification()
    out_path = Path(__file__).resolve().parent / "mcp_verification_evidence.json"
    out_path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
