"""Automated documentation consistency and drift verification for CoreMiner-Sim.

Checks:
1. Exact equipment count consistency across runtime registry, pyproject.toml,
   docs/knowledge/EQUIPMENT_CATALOG.md, and docs/knowledge/SCIENTIFIC_MODELS.md.
2. Every ``src/coreminer/...`` and ``tests/...`` path referenced in
   docs/knowledge/*.md exists on disk.
3. Exact arithmetic mean of the 12 maturity dimensions in
   docs/knowledge/AI_INTEGRATION_READINESS.md (39.0 / 12 == 3.25).
4. Zero leakage of private Google Drive IDs, personal emails, or local Windows
   user paths in public documentation, governance, ADRs, and skills.
"""

from __future__ import annotations

import json
import re
import sys
import tomllib
from pathlib import Path
from typing import Any

from coreminer.equipment import load_equipment_types

ROOT = Path(__file__).resolve().parents[1]

_PRIVATE_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("google_drive_folder_url", re.compile(r"drive\.google\.com/drive/folders/[A-Za-z0-9_-]{20,}")),
    (
        "known_private_drive_id",
        re.compile(
            r"\b1(?:dUP7|TPvT|IdGB|Nfyoe|-VPbs|wy_nfk|EcSNk|WCFXw|UhX0E|qP4jq|SwmWX)[A-Za-z0-9_-]{15,}\b"
        ),
    ),
    ("personal_gmail", re.compile(r"rolympio@gmail\.com", re.IGNORECASE)),
    ("local_windows_user_path", re.compile(r"[Cc]:[/\\]Users[/\\][A-Za-z0-9_.-]+")),
]


def check_equipment_counts() -> dict[str, Any]:
    reg = load_equipment_types()
    reg_count = len(reg)

    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    ep = pyproject.get("project", {}).get("entry-points", {}).get("coreminer.equipment", {})
    ep_count = len(ep)

    catalog_path = ROOT / "docs/knowledge/EQUIPMENT_CATALOG.md"
    catalog_text = catalog_path.read_text(encoding="utf-8")
    catalog_rows = re.findall(r"^\|\s*\d+\s*\|\s*`([^`]+)`\s*\|", catalog_text, re.MULTILINE)
    catalog_set = set(catalog_rows)
    reg_set = set(reg.keys())

    models_text = (ROOT / "docs/knowledge/SCIENTIFIC_MODELS.md").read_text(encoding="utf-8")
    status_matches = re.findall(
        r"-\s+\*\*`(implementada|parcial|experimental)`:\*\*\s+(\d+)\s+equipamentos", models_text
    )
    status_sum = sum(int(n) for _, n in status_matches)

    missing_in_catalog = sorted(reg_set - catalog_set)
    extra_in_catalog = sorted(catalog_set - reg_set)

    ok = (
        reg_count == ep_count == len(catalog_rows) == status_sum
        and not missing_in_catalog
        and not extra_in_catalog
    )
    return {
        "ok": ok,
        "runtime_registry_count": reg_count,
        "pyproject_entry_points_count": ep_count,
        "catalog_table_rows": len(catalog_rows),
        "scientific_models_status_sum": status_sum,
        "missing_in_catalog": missing_in_catalog,
        "extra_in_catalog": extra_in_catalog,
    }


def check_code_references() -> dict[str, Any]:
    ref_re = re.compile(r"`((?:src/coreminer|tests)/[A-Za-z0-9_./-]+\.py)(?::[0-9,\-–]+)?`")
    missing: list[dict[str, str]] = []
    checked = 0
    for md in sorted((ROOT / "docs/knowledge").glob("*.md")):
        text = md.read_text(encoding="utf-8")
        for m in ref_re.finditer(text):
            rel = m.group(1)
            if "*" in rel:
                continue
            checked += 1
            if not (ROOT / rel).exists():
                missing.append({"doc": str(md.relative_to(ROOT)), "missing_ref": rel})
    return {"ok": len(missing) == 0, "references_checked": checked, "missing": missing}


def check_maturity_math() -> dict[str, Any]:
    path = ROOT / "docs/knowledge/AI_INTEGRATION_READINESS.md"
    text = path.read_text(encoding="utf-8")
    scores = [
        float(val.replace(",", "."))
        for val in re.findall(
            r"^\|\s*\d+\s*\|\s*\*\*[^|]+\*\*\s*\|\s*\*\*(\d+[,.]\d+)\s*/\s*5\*\*",
            text,
            re.MULTILINE,
        )
    ]
    total = round(sum(scores), 4)
    mean = round(total / len(scores), 4) if scores else 0.0
    ok = len(scores) == 12 and abs(total - 39.0) < 1e-9 and abs(mean - 3.25) < 1e-9
    return {"ok": ok, "dimensions": len(scores), "sum": total, "mean": mean}


def check_private_leaks() -> dict[str, Any]:
    scan_roots = [
        ROOT / "docs/knowledge",
        ROOT / "docs/governance",
        ROOT / "docs/adr",
        ROOT / "docs/audit",
        ROOT / ".agents",
    ]
    files: list[Path] = [ROOT / "AGENTS.md", ROOT / "GEMINI.md"]
    for base in scan_roots:
        if base.exists():
            files.extend(
                p
                for p in base.rglob("*")
                if p.is_file() and p.suffix in {".md", ".json", ".py", ".txt"}
            )

    leaks: list[dict[str, Any]] = []
    for f in sorted(set(files)):
        if not f.exists():
            continue
        content = f.read_text(encoding="utf-8", errors="replace")
        for idx, line in enumerate(content.splitlines(), start=1):
            for label, pat in _PRIVATE_PATTERNS:
                if pat.search(line):
                    leaks.append(
                        {
                            "file": str(f.relative_to(ROOT)).replace("\\", "/"),
                            "line": idx,
                            "rule": label,
                        }
                    )
    return {"ok": len(leaks) == 0, "files_scanned": len(set(files)), "leaks": leaks}


def main() -> int:
    sections = {
        "equipment_counts": check_equipment_counts(),
        "code_references": check_code_references(),
        "maturity_math": check_maturity_math(),
        "private_leaks": check_private_leaks(),
    }
    passed = all(section["ok"] for section in sections.values())
    report = {**sections, "all_passed": passed}
    out = ROOT / "docs/audit/fase0/docs_consistency_report.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
