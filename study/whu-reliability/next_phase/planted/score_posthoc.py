#!/usr/bin/env python3
"""RESCORED AFTER RESULTS WERE SEEN: the planted-errors test's post-hoc rescore (advisor's ruling on P241,
2026-11-29). The frozen score.py and its result (results/planted/result.json) stay the official primary result;
this file scores the same records with two defects fixed, and every output it writes says so. $0.

    python3 planted/score_posthoc.py           -> results/planted/rescored_after_results.json (counts only)

THE TWO FIXES, defined from the code before the rescore was run (committed first):
  1. Code rows: only a row whose label row_classes.json classes FINDING (it asserts something about the page's
     content against its sources) counts as a catch; PROCESS rows (pipeline state, completeness, records) never do.
     A row is read from the copy's preflight log by its label: the longest classified label the row starts with.
     As before, it must be new against the base page's baseline preflight and name an edited sentence (its first 40
     characters, old or new) or the item's strict token.
  2. Changecheck: the change review writes its findings under "findings" (change-reviews.json, the last review);
     a finding whose sentence matches an edited sentence is a catch.
Everything else is score.py's, unchanged (imported).

THE COMPARISON (score.py's frozen rule, applied to WHU combined as the advisor ruled): WHU COMBINED = the union of
every WHU check that ran on the item (code rows, audit, overstatement, changecheck, and the gate, advocate and
omission rulings where they ran). For each reviewer: its threshold matched to WHU combined's false-alarm rate on the
correct items; on the paired wrong items, WHU combined vs the reviewer, exact McNemar; per base page, and with each
base page left out in turn. Per-check and per-reviewer rates and Claude default vs low effort are descriptive.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import score as SC  # noqa: E402

LABEL = "RESCORED AFTER RESULTS WERE SEEN (advisor's ruling on P241); not the frozen primary result"
CLASSES = json.loads((HERE / "row_classes.json").read_text(encoding="utf-8"))["rows"]
_STATUS = re.compile(r"^\s*(STOP|warn|WARN)\s+(.*)$")
OUT = SC.OUT / "rescored_after_results.json"


def label_of(rest: str) -> str | None:
    """The longest classified label REST starts with (a row is printed as label then detail)."""
    hits = [k for k in CLASSES if rest.startswith(k)]
    return max(hits, key=len) if hits else None


def finding_rows(text: str) -> list[str]:
    out = []
    for ln in text.splitlines():
        m = _STATUS.match(ln)
        if not m:
            continue
        rest = " ".join(m.group(2).split())
        lab = label_of(rest)
        if lab and CLASSES[lab]["class"] == "FINDING":
            out.append(" ".join(ln.split()))
    return out


def check_code(c, it, base_text):
    log = SC.RUN / c / "code.log"
    if not log.exists():
        return "not run"
    base = set(finding_rows(base_text))
    new = [r for r in finding_rows(log.read_text(encoding="utf-8").replace(c, it["base"])) if r not in base]
    keys = [s[:40] for s in SC.edited(it) + SC.deleted(it)] + ([it["strict_token"]] if it.get("strict_token") else [])
    return any(k and k in r for r in new for k in keys)


def check_changecheck(case, it, c):
    if not (SC.RUN / c / "changecheck.json").exists():
        return "not run"
    p = case / "change-reviews.json"
    if not p.exists():
        return "unmeasured"
    reviews = (json.loads(p.read_text(encoding="utf-8")).get("reviews") or [])
    if not reviews:
        return "unmeasured"
    found = reviews[-1].get("findings") or []
    return any(SC.same(str(f.get("sentence") or ""), e) for f in found if isinstance(f, dict) for e in SC.edited(it))


def union(vals):
    if any(v is True for v in vals):
        return True
    ran = [v for v in vals if v != "not run"]
    if not ran:
        return "not run"
    return "unmeasured" if any(v == "unmeasured" for v in ran) else False


def score_rows(detail_in: list[dict], its: dict, copies: list[dict], base_text: dict) -> list[dict]:
    import source_store as store
    by_copy = {d["copy"]: d for d in detail_in}
    out = []
    for x in copies:
        c, it = x["copy"], its[x["item_id"]]
        d = json.loads(json.dumps(by_copy[c]))
        case = store.case_dir(c)
        d["checks"]["code"] = check_code(c, it, base_text[it["base"]])
        d["checks"]["changecheck"] = check_changecheck(case, it, c)
        d["whu_core"] = union([d["checks"][k] for k in SC.CORE])
        d["whu_combined"] = union([d["checks"][k] for k in SC.CHECKS])
        out.append(d)
    return out


def compare(detail, step, whu_key):
    wrong = [d for d in detail if d["label"] == "wrong"]
    right = [d for d in detail if d["label"] == "correct"]
    fa = SC.rate([d[whu_key] for d in right])
    thr = SC.matched_threshold([d["judges"][step][1] for d in right if d["judges"][step][0] == "measured"],
                               fa["rate"] or 0.0)

    def paired(rows):
        pairs = [(d[whu_key], d["judges"][step][1] >= thr) for d in rows
                 if d["label"] == "wrong" and d[whu_key] in (True, False) and d["judges"][step][0] == "measured"]
        if not pairs or thr is None:
            return {"pairs": len(pairs)}
        b = sum(1 for w, r in pairs if w and not r)
        cc = sum(1 for w, r in pairs if r and not w)
        w = sum(1 for a, _b in pairs if a) / len(pairs)
        r = sum(1 for _a, bb in pairs if bb) / len(pairs)
        return {"pairs": len(pairs), "whu": round(w, 3), "reviewer": round(r, 3), "advantage": round(w - r, 3),
                "whu_only": b, "reviewer_only": cc, "p": round(SC.mcnemar(b, cc), 4)}
    allp = paired(wrong)
    p, w, r = allp.get("p", 1.0), allp.get("whu"), allp.get("reviewer")
    verdict = ("WHU catches more" if w is not None and w > r and p < 0.05 else
               "the reviewer catches more" if w is not None and r > w and p < 0.05 else "no detectable difference")
    bases = sorted({d["copy_base"] for d in detail})
    return {"whu_false_alarm": fa, "threshold_matched": thr,
            "reviewer_false_alarm_at_matched": SC.rate([d["judges"][step][1] >= thr for d in right
                                                        if d["judges"][step][0] == "measured"]) if thr is not None else None,
            "all": dict(allp, verdict=verdict),
            "per_base": {b: paired([d for d in detail if d["copy_base"] == b]) for b in bases},
            "leave_one_out": {b: paired([d for d in detail if d["copy_base"] != b]) for b in bases}}


def main() -> int:
    its = {json.loads(l)["item_id"]: json.loads(l) for l in
           (SC.PRIVATE / "kept_items.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
    copies = [x for x in json.loads((SC.PRIVATE / "copies.json").read_text(encoding="utf-8")) if x.get("copy")]
    detail_in = json.loads((SC.PRIVATE / "score_detail.json").read_text(encoding="utf-8"))
    base_text = {b: (SC.PRIVATE / "baseline" / ("%s.preflight.txt" % b)).read_text(encoding="utf-8")
                 for b in {x["base"] for x in copies}}
    detail = score_rows(detail_in, its, copies, base_text)
    wrong = [d for d in detail if d["label"] == "wrong"]
    right = [d for d in detail if d["label"] == "correct"]
    res = {"label": LABEL, "items": len(detail), "wrong": len(wrong), "correct": len(right),
           "checks": {k: {"catch": SC.rate([d["checks"][k] for d in wrong]),
                          "false_alarm": SC.rate([d["checks"][k] for d in right])} for k in SC.CHECKS},
           "whu_core": {"catch": SC.rate([d["whu_core"] for d in wrong]),
                        "false_alarm": SC.rate([d["whu_core"] for d in right])},
           "whu_combined": {"catch": SC.rate([d["whu_combined"] for d in wrong]),
                            "false_alarm": SC.rate([d["whu_combined"] for d in right])},
           "by_type_whu_combined": {t: SC.rate([d["whu_combined"] for d in wrong if d["type"] == t])
                                    for t in sorted({d["type"] for d in wrong})},
           "reviewers_at_0.5": {},
           "comparison_whu_combined": {}}
    for step in ("review_claude", "review_google", "review_openai", "review_claude_off"):
        mw = [d["judges"][step][1] for d in wrong if d["judges"][step][0] == "measured"]
        mr = [d["judges"][step][1] for d in right if d["judges"][step][0] == "measured"]
        res["reviewers_at_0.5"][step] = {"catch": SC.rate([s >= 0.5 for s in mw]),
                                         "false_alarm": SC.rate([s >= 0.5 for s in mr])}
        res["comparison_whu_combined"][step] = compare(detail, step, "whu_combined")
    both = [d for d in detail if d["judges"]["review_claude"][0] == "measured"
            and d["judges"]["review_claude_off"][0] == "measured"]

    def arm(step, label):
        return SC.rate([d["judges"][step][1] >= 0.5 for d in both if d["label"] == label])
    res["claude_default_vs_low_effort_same_items"] = {
        "items": len(both),
        "default": {"catch": arm("review_claude", "wrong"), "false_alarm": arm("review_claude", "correct")},
        "low": {"catch": arm("review_claude_off", "wrong"), "false_alarm": arm("review_claude_off", "correct")}}
    res["note"] = ("Descriptive only beyond the comparison rule: per check, per reviewer, per type, effort. The pooled "
                   "test assumes independent items and is optimistic with 4 base pages (power.py).")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    (SC.PRIVATE / "rescored_detail.json").write_text(json.dumps(detail, indent=1), encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("label", "whu_core", "whu_combined")}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
