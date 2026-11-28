#!/usr/bin/env python3
"""Backfill the model's ruling onto omissions.json rows code recorded after the model ruled (advisor's ruling on the
second-read count, 2026-11-28). $0, code only.

    python3 omission_rulings_backfill.py [--write]       every case folder under issues/; prints what it would set

An OVER_DECLARATIONS_BUDGET row was written with "ruling": null, losing the model's verdict (01e's S007@4687-4768:
ruled not_material by da2da8e35802b56e, recorded over budget). For each such row with no ruling, the latest
omission ruling in the case's rulings/rulings.jsonl with the same source and offsets, at or before the row's
decided_at, gives "ruling" (its id) and "model_verdict" (its verdict). Nothing else on the row or the file changes;
a row with no matching ruling is left as it is and reported. ruling.lean_no_place records both from now on.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OVER = "OVER_DECLARATIONS_BUDGET"


def rulings(case: Path) -> list[dict]:
    p = case / "rulings" / "rulings.jsonl"
    out = []
    for ln in (p.read_text(encoding="utf-8").splitlines() if p.exists() else []):
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if r.get("ruling_kind") == "omission" and r.get("source") and r.get("offsets") and r.get("id"):
            out.append(r)
    return out


def plan(case: Path) -> tuple[list[tuple[str, str, str]], list[str]]:
    p = case / "omissions.json"
    if not p.exists():
        return [], []
    doc = json.loads(p.read_text(encoding="utf-8"))
    rs = rulings(case)
    sets, missing = [], []
    for e in doc.get("omissions") or []:
        if e.get("outcome") != OVER or e.get("ruling"):
            continue
        hits = [r for r in rs if r["source"] == e.get("source") and list(r["offsets"]) == list(e.get("at") or [])
                and str(r.get("at") or "") <= str(e.get("decided_at") or "~")]
        if hits:
            r = max(hits, key=lambda x: str(x.get("at") or ""))
            sets.append((e["key"], r["id"], r.get("ruling")))
        else:
            missing.append(e["key"])
    return sets, missing


def apply(case: Path, sets: list[tuple[str, str, str]]) -> None:
    p = case / "omissions.json"
    doc = json.loads(p.read_text(encoding="utf-8"))
    want = {k: (rid, v) for k, rid, v in sets}
    for e in doc.get("omissions") or []:
        if e.get("key") in want and e.get("outcome") == OVER and not e.get("ruling"):
            e["ruling"], e["model_verdict"] = want[e["key"]]
    p.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    a = list(sys.argv[1:] if argv is None else argv)
    out = {}
    for case in sorted((ROOT / "issues").glob("WHU-*")):
        if case.name.startswith("WHU-SD-"):
            continue
        sets, missing = plan(case)
        if sets or missing:
            out[case.name] = {"set": [list(x) for x in sets], "no_ruling_found": missing}
            if "--write" in a and sets:
                apply(case, sets)
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
