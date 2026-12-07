"""Grava o contrato da API; os tipos TypeScript são gerados a partir dele."""

import json
from pathlib import Path

from coreminer.api import app

target = Path(__file__).parent.parent / "web" / "openapi.json"
target.write_text(json.dumps(app.openapi(), indent=2) + "\n", encoding="utf-8", newline="\n")
