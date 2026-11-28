#!/usr/bin/env python3
"""The planted-errors test's freeze (advisor's rulings 1 and 2 on P235; design §2.5).

    python3 planted/freeze.py write     record the sha256 of every frozen file into planted/FREEZE.json
    python3 planted/freeze.py verify    exit 3 on any mismatch (run.py calls verify() before any paid call)

FREEZE.json holds hashes only. The private files (keys and labels: kept_items.jsonl; the copy map; the subsets; the
reviewer inputs) stay in ~/Projects/whu-study-private/planted/; the committed ones (the design, the scoring code,
the prompts, the runner, the copy and input builders) are in the repo. The advisor does not read the keys.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PRIVATE = Path.home() / "Projects" / "whu-study-private" / "planted"
RECORD = HERE / "FREEZE.json"
COMMITTED = ("planted_errors_design.md", "planted_errors_addendum.md", "planted/score.py", "planted/prompts.py", "planted/run.py",
             "planted/copies.py", "planted/reviewer_input.py", "planted/plant_easy.py", "planted/bundle.py",
             "planted/key_check.py", "planted/second_read.py", "planted/estimate_final.py", "planted/fake_registry_check.py",
             "planted/power.py", "planted/freeze.py")
PRIVATE_FILES = ("kept_items.jsonl", "copies.json", "subsets.json", "reviewer_inputs.json", "keycheck.jsonl",
                 "second_read_inputs.json", "fake_registry_check.jsonl", "packets.json", "power.json")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def current() -> dict:
    out = {"committed": {}, "private": {}}
    for f in COMMITTED:
        out["committed"][f] = sha(HERE.parent / f)
    for f in PRIVATE_FILES:
        out["private"][f] = sha(PRIVATE / f)
    return out


def write() -> int:
    prev = []
    if RECORD.exists():                       # every earlier freeze is kept in the record: re-freezes are visible
        old = json.loads(RECORD.read_text(encoding="utf-8"))
        prev = list(old.get("previous") or []) + [{"sha256": sha(RECORD), "written_at": old.get("written_at")}]
    rec = dict(current(), previous=prev, written_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
               what=("sha256 of every frozen file of the planted-errors test; run.py refuses any paid call on a "
                     "mismatch. The private files are not in the repo; only their hashes are."))
    RECORD.write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"written": str(RECORD.relative_to(ROOT)), "files": len(COMMITTED) + len(PRIVATE_FILES)}))
    return 0


def verify() -> list[str]:
    if not RECORD.exists():
        return ["no FREEZE.json"]
    want = json.loads(RECORD.read_text(encoding="utf-8"))
    now = current()
    bad = []
    for part in ("committed", "private"):
        for f, h in want.get(part, {}).items():
            if now[part].get(f) != h:
                bad.append("%s/%s" % (part, f))
    return bad


if __name__ == "__main__":
    if sys.argv[1:] == ["write"]:
        sys.exit(write())
    bad = verify()
    print("ok" if not bad else "MISMATCH: " + ", ".join(bad))
    sys.exit(3 if bad else 0)
