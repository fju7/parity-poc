#!/usr/bin/env python3
"""The deferred second reading of NOT_MATERIAL judgements, as one measured check (advisor's ruling 3 on P235;
second_read_cost.md): the 75 recorded NOT_MATERIAL judgements of Q1-01's orchestrated runs 01b-01e re-read by the
Google judge (gemini-4-argon). Measures the disagreement rate; builds nothing into the pipeline.

    orch/run_env-style environments are applied per case;  python3 planted/second_read.py inputs   ($0, private)
    python3 planted/second_read.py run                                                          (paid; run.py)

Inputs per judgement: the question; the premise's scope (covers and out); the page's sentences bound to the
finding's source; the finding's own span with CONTEXT characters on each side. Ledger issue
whu-validity-sd-secondread. A reply not exactly one JSON object is asked once more, then unmeasured.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
W = ROOT / "backend" / "scripts" / "whatholdsup"
PRIVATE = Path.home() / "Projects" / "whu-study-private" / "planted"
CASES = ("whu-lean-orch-t1-q1-01b", "whu-lean-orch-t1-q1-01c", "whu-lean-orch-t1-q1-01d", "whu-lean-orch-t1-q1-01e")
CONTEXT = 600
ISSUE = "whu-validity-sd-secondread"

CODE = r'''
import json, sys
sys.path.insert(0, %(w)r)
import bindings as B, coverage_check as C, omissions as O, premise as PM, ruling as R, source_store as st
import audit_stage as A
slug = %(slug)r
case = st.case_dir(slug); held = R.held_texts(slug)
q = json.loads((case / "issue.json").read_text())["question"]
sc = PM.scope_of(slug)
scope = "covers: %%s; out: %%s" %% (sc.get("covers") or "", "; ".join(o.get("what", "") for o in sc.get("out") or []))
rows = B.load(slug).get("bindings") or {}
said = {}
for r in rows.values():
    if r.get("on_page") and not B.is_declaration_row(r):
        for sid in A.sources_of(r):
            said.setdefault(sid, []).append(r.get("sentence") or "")
out = []
for k, d in (C.load(case, raw=True).get("declarations") or {}).items():
    if d.get("state") == "not_material":
        sid, rg = k.split("@"); a, b = (int(x) for x in rg.split("-"))
        out.append({"case": slug, "key": k, "from": "coverage", "source": sid, "at": [a, b]})
# THE MODEL'S RULING DECIDES, NOT THE RECORDED OUTCOME: code may record a not_material ruling under another outcome
# (01e's S007@4687-4768 was ruled not_material, then recorded OVER_DECLARATIONS_BUDGET with ruling None, past the
# declarations budget). The latest omission ruling for each (source, offsets) in rulings/rulings.jsonl is read.
ruled = {}
rp = case / "rulings" / "rulings.jsonl"
for ln in (rp.read_text(encoding="utf-8").splitlines() if rp.exists() else []):
    try:
        r = json.loads(ln)
    except ValueError:
        continue
    if r.get("ruling_kind") == "omission" and r.get("source") and r.get("offsets"):
        ruled[(r["source"], tuple(r["offsets"]))] = r.get("ruling")
for e in O.load(case, raw=True).get("omissions") or []:
    if not e.get("at"):
        continue
    model = ruled.get((e["source"], tuple(e["at"])))
    if e.get("outcome") == "NOT_MATERIAL" or model == "not_material":
        out.append({"case": slug, "key": e["key"], "from": "omissions", "source": e["source"], "at": list(e["at"]),
                    "recorded_outcome": e.get("outcome"), "model_ruling": model})
for x in out:
    t = held.get(x["source"]) or ""
    a, b = x["at"]
    x["finding"] = t[max(0, a - %(ctx)d):a] + " >>> " + t[a:b] + " <<< " + t[b:b + %(ctx)d]
    x["question"], x["scope"] = q, scope
    x["said"] = "\n".join(said.get(x["source"], [])[:40])
print(json.dumps(out))
'''


def inputs() -> int:
    py = str(ROOT / "backend" / "venv" / "bin" / "python3")
    allx = []
    for slug in CASES:
        r = subprocess.run([py, str(W / "orch" / "run_env.py"), slug, "--", py, "-c",
                            CODE % {"w": str(W), "slug": slug, "ctx": CONTEXT}], cwd=str(W),
                           capture_output=True, text=True)
        if r.returncode:
            raise SystemExit("%s: %s" % (slug, r.stderr[-800:]))
        allx += json.loads(r.stdout.strip().splitlines()[-1])
    (PRIVATE / "second_read_inputs.json").write_text(json.dumps(allx, indent=1, ensure_ascii=False), encoding="utf-8")
    from collections import Counter
    print(json.dumps({"judgements": len(allx), "by_case": Counter(x["case"] for x in allx),
                      "by_from": Counter(x["from"] for x in allx)}, indent=1))
    return 0


def run() -> int:
    sys.path.insert(0, str(HERE))
    sys.path.insert(0, str(HERE.parent))
    sys.path.insert(0, str(W))
    import judge_google as JG
    import prompts as PR
    import reply_json as RJ
    xs = json.loads((PRIVATE / "second_read_inputs.json").read_text(encoding="utf-8"))
    out_p = PRIVATE / "second_read_results.jsonl"
    done = {json.loads(l)["key"] + json.loads(l)["case"] for l in out_p.read_text(encoding="utf-8").splitlines()
            if l.strip()} if out_p.exists() else set()
    gc = JG.client()
    guard = JG.Guard(ISSUE, 3.15)
    with out_p.open("a", encoding="utf-8") as fh:
        for x in xs:
            if x["key"] + x["case"] in done:
                continue
            text = PR.SECOND_READ % {k: x[k] for k in ("question", "scope", "said", "finding")}
            worst = JG.worst_usd(JG.approx_tokens(text))
            verdict, why, usd = None, "unusable reply", 0.0
            for attempt in (1, 2):
                guard.take(worst)
                try:
                    reply, _u, cost, _ref = JG.call(gc, text, ISSUE, "planted-second-read")
                finally:
                    guard.done(worst)
                usd += cost
                try:
                    v = RJ.value(reply, "object")
                    m = str(v.get("material") or "").lower()
                    if m in ("yes", "no"):
                        verdict, why = m, str(v.get("why") or "")[:300]
                        break
                except RJ.Invalid:
                    pass
            fh.write(json.dumps({"case": x["case"], "key": x["key"], "from": x["from"], "material": verdict,
                                 "why": why, "usd": round(usd, 6)}) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit({"inputs": inputs, "run": run}[sys.argv[1]]())
