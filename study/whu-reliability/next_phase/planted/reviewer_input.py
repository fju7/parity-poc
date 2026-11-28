#!/usr/bin/env python3
"""The LLM-alone reviewer's source material for one copy (advisor's ruling 3 on P235): the union of what WHU's
checks received for that page. $0, code only.

Per held source, the union of:
  * the audit's view: for every page sentence bound to the source, the bound passages and the top-k retrieved
    passages (passage_index.retrieve with the sentence's bound span, as lean_audit sends them);
  * coverage's headline units of the source (coverage_check.units_of, the units the coverage row accounts for);
  * the advocate's view: the LEAN_K passages BM25 finds for the source's bound sentences (source_advocate.held_view's
    retrieval), what its re-quotes and re-asks are shown.
Ranges are merged and delivered with passage_index.deliver. Recorded per item (copy): the ranges and the sha256 of
the delivered text, in the private run folder; the text itself stays private.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "backend" / "scripts" / "whatholdsup"))


def ranges_for(slug: str) -> dict[str, list[tuple[int, int]]]:
    import audit_stage as A
    import bindings as B
    import coverage_check as C
    import passage_index as P
    import premise as PM
    import ruling as R
    import source_advocate as SA
    held = R.held_texts(slug)
    rows = B.load(slug).get("bindings") or {}
    out: dict[str, list] = {sid: [] for sid in held}
    by_source: dict[str, list[str]] = {}
    for r in rows.values():
        if not r.get("on_page") or B.is_declaration_row(r) or not r.get("sentence"):
            continue
        for sid, q in R.quotations(r, held):
            got = P.retrieve(held[sid], r["sentence"], [q])
            out[sid] += [tuple(x) for x in got["bound"]] + [(a, b) for a, b, _s in got["retrieved"]]
            by_source.setdefault(sid, []).append(r["sentence"])
    srcs = {s["id"]: s for s in C._sources(slug)}
    spans = C.bound_ranges(rows, held)
    for sid in C.relied_on(slug, rows, PM.load(slug) or {}):
        if sid in held:
            out[sid] += [tuple(u["at"]) for u in C.units_of(srcs.get(sid) or {"id": sid}, held[sid], spans.get(sid))]
    for sid, sents in by_source.items():
        top = P.index_of(held[sid]).top(" ".join(sents), SA.LEAN_K)
        out[sid] += [(p.start, p.end) for p, _sc in top]
    return {sid: P.merge(v) for sid, v in out.items() if v}


def material(slug: str) -> tuple[str, dict]:
    """(the numbered source material for the prompt, the record: ranges, chars, sha256)."""
    import passage_index as P
    import ruling as R
    import source_store as store
    held = R.held_texts(slug)
    srcs = json.loads((store.case_dir(slug) / "sources.json").read_text(encoding="utf-8")).get("sources") or []
    num = {s.get("id"): n for n, s in enumerate(srcs, 1)}
    rg = ranges_for(slug)
    parts = []
    for sid in sorted(rg, key=lambda s: num.get(s, 99)):
        title = next((s.get("title") for s in srcs if s.get("id") == sid), sid)
        parts.append("[%s] %s\n%s" % (num.get(sid, "?"), title, P.deliver(held[sid], rg[sid])))
    text = "\n\n".join(parts)
    return text, {"ranges": {k: [list(x) for x in v] for k, v in rg.items()}, "chars": len(text),
                  "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()}
