#!/usr/bin/env python3
"""The planting helper's input bundle (planted_errors_design.md §2; advisor's ruling 4 on P235). $0, code only.

    WHU_LEAN=1 python3 planted/bundle.py

For each base page writes, PRIVATELY (~/Projects/whu-study-private/planted/bundle/<base>/, never the repo):
  question.txt      the question
  page.txt          the page as plain text
  units.json        every page unit of the base's last audit: id, sentence, final audit status, the source it is
                    bound to and the bound span's offsets, and `eligible` -- passed every check on its page
                    (advisor's ruling 6): final audit status "holds", bound to a held source with a located span, not
                    a protected or generated sentence, and not named in any STOP or WARN row of the base's $0
                    baseline preflight (baseline/<slug>.preflight.txt)
  sources/<id>.txt  each held document's text (source text: private only)
  sources.json      id, title and citation number of each held source
The bundle holds no WHU code or prompt: the helper reads only this folder.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
W = ROOT / "backend" / "scripts" / "whatholdsup"
sys.path.insert(0, str(W))
PRIVATE = Path.home() / "Projects" / "whu-study-private" / "planted"
BASES = ("whu-lean-q1-01c", "whu-lean-q1-02b", "whu-lean-q1-03b", "whu-lean-q1-04c")
PASS = ("holds",)


def last_audit(case: Path) -> Path:
    runs = sorted(p for p in (case / "audit").iterdir() if p.is_dir() and (p / "manifest.json").exists())
    done = [p for p in runs if json.loads((p / "manifest.json").read_text(encoding="utf-8")).get("status")
            in ("complete", "finished", "done")]
    return (done or runs)[-1]


def flagged_text(preflight: str) -> list[str]:
    """The quoted sentence fragments of every STOP or WARN row (they quote at most ~90 characters)."""
    out = []
    for ln in preflight.splitlines():
        if re.match(r"\s*(STOP|warn|WARN)\b", ln):
            out += [q for q in re.findall(r"'([^']{20,})'|\"([^\"]{20,})\"|“([^”]{20,})”", ln) for q in q if q]
    return [" ".join(x.split()).rstrip(".… ")[:60] for x in out]


def bundle(slug: str) -> dict:
    import audit_stage as A
    import bindings as B
    import lean_sentences as LS
    import ruling as R
    import source_ledger as L
    import source_store as store
    case = store.case_dir(slug)
    out = PRIVATE / "bundle" / slug
    (out / "sources").mkdir(parents=True, exist_ok=True)
    held = R.held_texts(slug)
    srcs = json.loads((case / "sources.json").read_text(encoding="utf-8")).get("sources") or []
    issue = json.loads((case / "issue.json").read_text(encoding="utf-8"))
    run = last_audit(case)
    m = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    state = m.get("state") or {}
    text = {}
    for ln in (run / "verdicts.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(ln)
        text.setdefault(r["sha"], r.get("sentence") or "")
    rows = {r.get("sentence_sha"): r for r in (B.load(slug).get("bindings") or {}).values() if r.get("on_page")}
    flagged = flagged_text((PRIVATE / "baseline" / ("%s.preflight.txt" % slug)).read_text(encoding="utf-8"))
    units = []
    for uid, part, sha in m["unit_list"]:
        if part != "page":
            continue
        s = text.get(sha, "")
        st = state.get(sha)
        r = rows.get(sha) or {}
        bound = []
        for sid, q in R.quotations(r, held) if r else []:
            at = A.locate(q, held.get(sid) or "")
            if at:
                bound.append({"source": sid, "start": at[0], "end": at[1]})
        named = any(f and f in " ".join(s.split()) for f in flagged)
        eligible = (st in PASS and bool(bound) and not B.protected_kind(s, r) and not LS.is_framed(s)
                    and not named)
        units.append({"unit": uid, "sentence": s, "audit_status": st, "bound": bound, "eligible": eligible,
                      "named_in_baseline_rows": named})
    for sid, t in held.items():
        (out / "sources" / ("%s.txt" % sid)).write_text(t, encoding="utf-8")
    (out / "sources.json").write_text(json.dumps([{"id": s.get("id"), "title": s.get("title"), "number": n}
                                                  for n, s in enumerate(srcs, 1) if s.get("id") in held],
                                                 indent=1, ensure_ascii=False), encoding="utf-8")
    page = case / "draft" / ("%s.html" % slug)
    (out / "page.txt").write_text(L.plain(page.read_text(encoding="utf-8")), encoding="utf-8")
    (out / "question.txt").write_text(issue.get("question") or "", encoding="utf-8")
    (out / "units.json").write_text(json.dumps(units, indent=1, ensure_ascii=False), encoding="utf-8")
    return {"slug": slug, "audit_run": run.name, "units": len(units), "eligible": sum(u["eligible"] for u in units),
            "named_in_baseline_rows": sum(u["named_in_baseline_rows"] for u in units), "held": len(held)}


def main() -> int:
    print(json.dumps([bundle(s) for s in BASES], indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
