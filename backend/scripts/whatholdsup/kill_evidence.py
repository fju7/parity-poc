"""The kill condition's evidence: every span the decision relies on, recorded and verified (advisor's ruling 2 on
P223-P229, 2026-11-28).

WHU-OT1-04i's kill test recorded one span (S005) while its note relied on S003 and S004 too. Now
orch/premise_reading.kill_spans records a span for every source the decision cites and refuses a note that names a
source with none; and this row, under lean, checks the record as it stands:

  * every recorded span (kill_condition_tested.evidence_all, else .evidence) names a held source, has offsets, and
    its span_sha256 equals the sha256 of the held text at those offsets -- verified like any binding;
  * every source id the note names (S001, ...) has a recorded span.

A tested kill condition failing either STOPs. Read-only; $0.
"""
from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

OK, BAD = "ok", "BLOCKED"
ROW = "kill condition's evidence recorded and verified"
SOURCE_ID = re.compile(r"\bS\d{3}\b")


def spans_of(tested: dict) -> list[dict]:
    got = (tested or {}).get("evidence_all")
    if isinstance(got, list) and got:
        return [x for x in got if isinstance(x, dict)]
    ev = (tested or {}).get("evidence")
    return [ev] if isinstance(ev, dict) else []


def problems(tested: dict, held: dict[str, str]) -> list[str]:
    out = []
    spans = spans_of(tested)
    if not spans:
        out.append("no evidence span recorded")
    for x in spans:
        sid, at = x.get("source"), x.get("offsets")
        if sid not in held or not (isinstance(at, list) and len(at) == 2):
            out.append("%s: no held text or no offsets" % sid)
            continue
        if hashlib.sha256(held[sid][at[0]:at[1]].encode("utf-8")).hexdigest() != x.get("span_sha256"):
            out.append("%s@%d-%d: the held text at those offsets does not match the recorded span" % (sid, at[0], at[1]))
    bare = sorted(set(SOURCE_ID.findall(str((tested or {}).get("note") or ""))) - {x.get("source") for x in spans})
    if bare:
        out.append("the kill note names %s with no recorded, verified span" % ", ".join(bare))
    return out


def preflight_rows(slug: str, held: dict | None = None) -> list[tuple[str, str, str]]:
    import premise as PM
    import ruling as R
    t = (PM.load(slug) or {}).get("kill_condition_tested") or {}
    if not (t.get("by") and t.get("result")):
        return []                                  # not tested: premise.py's "kill condition tested" row says so
    held = held if held is not None else R.held_texts(slug)
    bad = problems(t, held)
    if bad:
        return [(ROW, BAD, "%s: %s" % (t.get("result"), "; ".join(bad)))]
    return [(ROW, OK, "%s: %d span(s), each verified against its held text; the note names no other source"
             % (t.get("result"), len(spans_of(t))))]
