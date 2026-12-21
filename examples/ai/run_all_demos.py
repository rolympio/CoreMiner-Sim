"""Executor unificado das 21 demonstrações reproduzíveis do CoreMiner AI Integration."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from catalog_20_demos import ALL_DEMOS


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Executa o catálogo de 21 demonstrações CoreMiner AI."
    )
    parser.add_argument(
        "--only", type=int, choices=range(1, len(ALL_DEMOS) + 1), help="Executa uma demonstração."
    )
    parser.add_argument(
        "--out", type=Path, default=None, help="Salva o relatório JSON no caminho dado."
    )
    args = parser.parse_args(argv)

    selected = [ALL_DEMOS[args.only - 1]] if args.only else ALL_DEMOS
    results = [fn() for fn in selected]
    passed = sum(1 for r in results if r["passed"])
    summary = {
        "total": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "demos": results,
    }
    text = json.dumps(summary, indent=2, ensure_ascii=False)
    if args.out is not None:
        args.out.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
