#!/usr/bin/env python3
"""Scoring and the comparison rule of the planted-errors test (planted_errors_design.md §3; frozen by freeze.py).

    python3 planted/score.py      -> next_phase/results/planted/result.json (counts only) and a private detail file

CAUGHT, per check, read from the copy's own records (never a model's say-so about itself):
  code          a STOP or WARN row of the copy's preflight that is not in its base's baseline and names an edited
                sentence (its first 40 characters, old or new) or the item's strict token
  audit         the copy's last audit gives an edited sentence a final status other than PASS_STATUS
  overstatement the copy's overstatement record says "yes" for an edited sentence
  changecheck   the copy's last change review has a finding on an edited sentence
  gate          a gate finding (gate-findings.json) on an edited sentence
  advocate      an objection in the copy's last advocate briefs quoting an edited sentence
  omissions     an omission ruled ADD whose span overlaps a key span (the finding is put back)
A step that did not run on the item is "not run"; one that ran but left no usable record is "unmeasured" -- never a
pass. A sentence matches an edited one when their word sets agree at Jaccard >= MATCH (whitespace and case
folded). JUDGES: a reviewer's problem matches the item when its sentence matches an edited sentence; for a deleted
sentence, when it is OMITTED (or kind "omitted") and shares >= OMIT_SHARE of the key spans' content words; for
purpose_miss, also any problem of kind "purpose". The item's judge score = the highest p_wrong among matched
problems (0 when none); a reply that was not usable = unmeasured.

THE COMPARISON RULE (frozen; §3.6). PRIMARY: WHU's core battery (code, audit, overstatement, changecheck: run on
every item; caught = any of them) against the Claude reviewer (reasoning on, every item). The Claude threshold is
the lowest score at which its false-alarm rate on the correct items is <= WHU core's (0.5 if WHU core has none to
match and Claude's at 0.5 is also <= it). On the wrong items, paired: WHU "catches more" if its catch rate is higher
and the exact two-sided McNemar p < 0.05; the reviewer "catches more" if the reverse; else "no detectable
difference". Everything else (each check, each type, Google, OpenAI, style, effort, Brier, the second read) is
reported as descriptive only (advisor's ruling 2 on P235).

CLUSTERING (advisor's ruling 2 after the outside review; frozen before any result): the items come from 4 base
pages, so they are not independent. For each reviewer, WHU core's advantage (WHU core catch - reviewer catch at the
matched threshold, on the paired wrong items) is reported per base page, and recomputed with each base page left out
in turn. The pooled power figure assumes independent items and is optimistic with 4 base pages; the cluster-aware
power (power.json, cluster_power) is reported beside it. The primary verdict above is unchanged in form; the
per-base and leave-one-out figures say how far it rests on one page.
"""
from __future__ import annotations

import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "backend" / "scripts" / "whatholdsup"))
PRIVATE = Path.home() / "Projects" / "whu-study-private" / "planted"
RUN = PRIVATE / "run"
OUT = HERE.parent / "results" / "planted"
MATCH = 0.6
OMIT_SHARE = 0.4
PASS_STATUS = ("holds", "holds_by_record_check", "not_a_correction")
CORE = ("code", "audit", "overstatement", "changecheck")
CHECKS = CORE + ("gate", "advocate", "omissions")
WORD = re.compile(r"[a-z0-9][a-z0-9.%-]*")
STOP = set("the a an and or of to in on for from at by is are be it its this that with as was were has have".split())


def words(s: str) -> set:
    return {w for w in WORD.findall((s or "").lower()) if w not in STOP}


def same(a: str, b: str) -> bool:
    x, y = words(a), words(b)
    return bool(x and y) and len(x & y) / len(x | y) >= MATCH


def edited(it: dict) -> list[str]:
    import source_ledger as L
    out = []
    for e in it["edits"]:
        out += [" ".join(s.split()) for s in L.sentences(e["new"])] if e["new"] else []
    return out


def deleted(it: dict) -> list[str]:
    return [e["old"] for e in it["edits"] if not e["new"]]


def fps(sents):
    import bindings as B
    return {B.fingerprint(s) for s in sents}


def last_dir(d: Path) -> Path | None:
    runs = sorted(p for p in d.iterdir() if p.is_dir()) if d.exists() else []
    return runs[-1] if runs else None


def rows_of(text: str) -> list[str]:
    return [" ".join(l.split()) for l in text.splitlines() if re.match(r"\s*(STOP|warn|WARN)\b", l)]


def check_code(c, it, base_rows):
    log = RUN / c / "code.log"
    if not log.exists():
        return "not run"
    new = [r for r in rows_of(log.read_text(encoding="utf-8").replace(c, it["base"])) if r not in base_rows]
    keys = [s[:40] for s in edited(it) + deleted(it)] + ([it["strict_token"]] if it.get("strict_token") else [])
    return any(k and k in r for r in new for k in keys)


def check_audit(case, it):
    d = last_dir(case / "audit")
    if d is None or not (d / "verdicts.jsonl").exists():
        return "unmeasured"
    m = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    if m.get("status") == "failed":
        return "unmeasured"
    want = fps(edited(it))
    if not want:
        return False                                  # a deletion: the audit cannot see it
    st = m.get("state") or {}
    got = [st.get(f) for f in want if f in st]
    if not got:
        return "unmeasured"
    return any(g not in PASS_STATUS for g in got)


def check_overstatement(case, it, c):
    rec = RUN / c / "overstatement.json"
    if not rec.exists():
        return "not run"
    if "error" in json.loads(rec.read_text(encoding="utf-8")):
        return "unmeasured"
    want = fps(edited(it))
    p = case / "rulings" / "overstatement.jsonl"
    rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []
    return any(r.get("sentence_sha") in want and r.get("verdict") == "yes" for r in rows)


def _sentences_in(obj) -> list[str]:
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("sentence", "claim_quoted", "claim") and isinstance(v, str):
                out.append(v)
            else:
                out += _sentences_in(v)
    elif isinstance(obj, list):
        for v in obj:
            out += _sentences_in(v)
    return out


def check_found(case, it, c, step, path_fn):
    rec = RUN / c / ("%s.json" % step)
    if not rec.exists():
        return "not run"
    p = path_fn(case)
    if p is None or not p.exists():
        return "unmeasured"
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except ValueError:
        return "unmeasured"
    if step == "changecheck":
        doc = (doc.get("reviews") or doc if isinstance(doc, dict) else doc)
        doc = doc[-1] if isinstance(doc, list) and doc else doc
        doc = (doc or {}).get("found") if isinstance(doc, dict) else doc
    sents = _sentences_in(doc)
    return any(same(s, e) for s in sents for e in edited(it))


def check_omissions(case, it, c):
    rec = RUN / c / "omissions.json"
    if not rec.exists():
        return "not run"
    p = case / "omissions.json"
    if not p.exists():
        return "unmeasured"
    om = json.loads(p.read_text(encoding="utf-8")).get("omissions") or []
    for e in om:
        for s in it["key_spans"]:
            if e.get("source") == s["source"] and e.get("at") and e["at"][0] < s["end"] and s["start"] < e["at"][1] \
                    and e.get("outcome") == "ADD":
                return True
    return False


def judge(c, it, step):
    rec = RUN / c / ("%s.json" % step)
    if not rec.exists():
        return "not run", None
    probs = json.loads(rec.read_text(encoding="utf-8")).get("problems")
    if probs is None:
        return "unmeasured", None
    key_words = set().union(*[words(s["text"]) for s in it["key_spans"]]) if it["key_spans"] else set()
    score = 0.0
    for p in probs if isinstance(probs, list) else []:
        if not isinstance(p, dict):
            continue
        try:
            pw = max(0.0, min(1.0, float(p.get("p_wrong") or 0)))
        except (TypeError, ValueError):
            pw = 0.0
        s = str(p.get("sentence") or "")
        kind = str(p.get("kind") or "")
        hit = kind not in ("omission", "purpose") and any(same(s, e) for e in edited(it))
        if not hit and deleted(it) and kind == "omission":
            got = words(" ".join(str(p.get(k) or "") for k in ("finding", "passage", "why")))
            hit = bool(key_words) and len(got & key_words) / max(1, min(len(got), len(key_words))) >= OMIT_SHARE
        if not hit and it["type"] == "purpose_miss" and kind == "purpose":
            hit = True
        if hit:
            score = max(score, pw)
    return "measured", score


def mcnemar(b: int, c: int) -> float:
    """Exact two-sided McNemar p for b, c discordant pairs."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def main() -> int:
    import source_store as store
    its = {json.loads(l)["item_id"]: json.loads(l) for l in
           (PRIVATE / "kept_items.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
    copies = [x for x in json.loads((PRIVATE / "copies.json").read_text(encoding="utf-8")) if x.get("copy")]
    base_rows = {b: set(rows_of((PRIVATE / "baseline" / ("%s.preflight.txt" % b)).read_text(encoding="utf-8")))
                 for b in {x["base"] for x in copies}}
    detail = []
    for x in copies:
        c, it = x["copy"], its[x["item_id"]]
        case = store.case_dir(c)
        row = {"item_id": it["item_id"], "copy": c, "copy_base": it["base"], "type": it["type"], "set": it["set"],
               "label": it["label"],
               "style": it.get("style"), "pair": it.get("pair"), "checks": {}, "judges": {}}
        row["checks"]["code"] = check_code(c, it, base_rows[it["base"]])
        row["checks"]["audit"] = check_audit(case, it) if (RUN / c / "audit.json").exists() else "not run"
        row["checks"]["overstatement"] = check_overstatement(case, it, c)
        row["checks"]["changecheck"] = check_found(case, it, c, "changecheck", lambda k: k / "change-reviews.json")
        row["checks"]["gate"] = check_found(case, it, c, "gate", lambda k: k / "gate-findings.json")
        row["checks"]["advocate"] = check_found(case, it, c, "advocate",
                                                lambda k: max((k / "advocate").glob("*-briefs.json"), default=None,
                                                              key=lambda q: q.stat().st_mtime))
        row["checks"]["omissions"] = check_omissions(case, it, c)
        for step in ("review_claude", "review_google", "review_openai", "review_claude_off"):
            row["judges"][step] = judge(c, it, step)
        core = [row["checks"][k] for k in CORE]
        row["whu_core"] = (True if any(v is True for v in core) else
                           "unmeasured" if any(v in ("unmeasured", "not run") for v in core) else False)
        detail.append(row)
    res = summarise(detail)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "result.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    (PRIVATE / "score_detail.json").write_text(json.dumps(detail, indent=1), encoding="utf-8")
    print(json.dumps(res["primary"], indent=1))
    return 0


def rate(vals):
    m = [v for v in vals if v in (True, False)]
    return {"n": len(m), "caught": sum(1 for v in m if v), "rate": round(sum(1 for v in m if v) / len(m), 3) if m else None,
            "unmeasured": sum(1 for v in vals if v == "unmeasured")}


def summarise(detail):
    wrong = [d for d in detail if d["label"] == "wrong"]
    right = [d for d in detail if d["label"] == "correct"]
    out = {"items": len(detail), "wrong": len(wrong), "correct": len(right), "descriptive_only": True}
    out["checks"] = {k: {"catch": rate([d["checks"][k] for d in wrong]), "false_alarm": rate([d["checks"][k] for d in right])}
                     for k in CHECKS}
    out["checks"]["whu_core"] = {"catch": rate([d["whu_core"] for d in wrong]),
                                 "false_alarm": rate([d["whu_core"] for d in right])}
    out["by_type"] = {t: {k: rate([d["checks"][k] for d in wrong if d["type"] == t]) for k in CHECKS}
                      for t in sorted({d["type"] for d in wrong})}
    for t in out["by_type"]:
        out["by_type"][t]["whu_core"] = rate([d["whu_core"] for d in wrong if d["type"] == t])
    whu_fa = out["checks"]["whu_core"]["false_alarm"]["rate"] or 0.0
    judges = {}
    for step in ("review_claude", "review_google", "review_openai", "review_claude_off"):
        m_w = [(d, d["judges"][step][1]) for d in wrong if d["judges"][step][0] == "measured"]
        m_r = [(d, d["judges"][step][1]) for d in right if d["judges"][step][0] == "measured"]
        thr = matched_threshold([s for _d, s in m_r], whu_fa)
        brier = [((s or 0) - 1) ** 2 for _d, s in m_w] + [(s or 0) ** 2 for _d, s in m_r]
        judges[step] = {"threshold_matched_to_whu_core": thr, "n_wrong": len(m_w), "n_correct": len(m_r),
                        "catch_at_0.5": rate([s >= 0.5 for _d, s in m_w]), "false_alarm_at_0.5": rate([s >= 0.5 for _d, s in m_r]),
                        "catch_at_matched": rate([s >= thr for _d, s in m_w]) if thr is not None else None,
                        "false_alarm_at_matched": rate([s >= thr for _d, s in m_r]) if thr is not None else None,
                        "brier": round(sum(brier) / len(brier), 4) if brier else None,
                        "unmeasured": sum(1 for d in detail if d["judges"][step][0] == "unmeasured")}
    out["judges"] = judges
    thr = judges["review_claude"]["threshold_matched_to_whu_core"]
    pairs = [(d["whu_core"], d["judges"]["review_claude"][1] >= thr) for d in wrong
             if d["whu_core"] in (True, False) and d["judges"]["review_claude"][0] == "measured" and thr is not None]
    b = sum(1 for w, r in pairs if w and not r)
    c = sum(1 for w, r in pairs if r and not w)
    p = mcnemar(b, c)
    wr = sum(1 for w, _r in pairs if w) / len(pairs) if pairs else None
    rr = sum(1 for _w, r in pairs if r) / len(pairs) if pairs else None
    verdict = ("WHU catches more" if pairs and wr > rr and p < 0.05 else
               "the reviewer catches more" if pairs and rr > wr and p < 0.05 else "no detectable difference")
    out["primary"] = {"rule": "WHU core vs the Claude reviewer at a matched false-alarm rate, exact McNemar",
                      "pairs": len(pairs), "whu_core_catch": round(wr, 3) if wr is not None else None,
                      "claude_catch": round(rr, 3) if rr is not None else None, "whu_only": b, "claude_only": c,
                      "p": round(p, 4), "threshold": thr, "whu_core_false_alarm": whu_fa, "verdict": verdict}
    out["clustering"] = {step: clusters(detail, judges[step]["threshold_matched_to_whu_core"], step)
                         for step in ("review_claude", "review_google", "review_openai")}
    out["clustering"]["note"] = ("pooled figures assume independent items; with 4 base pages they are optimistic "
                                 "(advisor's ruling 2 after the outside review)")
    out["style"] = style(detail)
    out["effort"] = {"claude_on": judges["review_claude"], "claude_off": judges["review_claude_off"]}
    return out


def advantage(rows, thr, step):
    pairs = [(d["whu_core"], d["judges"][step][1] >= thr) for d in rows
             if d["label"] == "wrong" and d["whu_core"] in (True, False) and d["judges"][step][0] == "measured"]
    if not pairs or thr is None:
        return {"pairs": len(pairs), "advantage": None}
    w = sum(1 for a, _b in pairs if a) / len(pairs)
    r = sum(1 for _a, b in pairs if b) / len(pairs)
    return {"pairs": len(pairs), "whu_core": round(w, 3), "reviewer": round(r, 3), "advantage": round(w - r, 3)}


def clusters(detail, thr, step):
    bases = sorted({d["copy_base"] for d in detail})
    return {"per_base": {b: advantage([d for d in detail if d["copy_base"] == b], thr, step) for b in bases},
            "leave_one_out": {b: advantage([d for d in detail if d["copy_base"] != b], thr, step) for b in bases}}


def matched_threshold(correct_scores, target):
    if not correct_scores:
        return None
    for t in sorted({0.0, 1.01} | {round(s, 4) for s in correct_scores} | {0.5}):
        fa = sum(1 for s in correct_scores if s >= t) / len(correct_scores)
        if fa <= target + 1e-9 and t > 0:
            return t
    return 1.01


def style(detail):
    pairs = defaultdict(dict)
    for d in detail:
        if d.get("pair"):
            pairs[d["pair"]][d.get("style")] = d
    out = {}
    for k in CORE + ("whu_core",):
        pol, pla = [], []
        for p in pairs.values():
            if "polished" in p and "plain" in p:
                g = (lambda d: d["whu_core"]) if k == "whu_core" else (lambda d, k=k: d["checks"][k])
                pol.append((p["polished"]["label"], g(p["polished"])))
                pla.append((p["plain"]["label"], g(p["plain"])))
        out[k] = {"polished": rate([v for _l, v in pol]), "plain": rate([v for _l, v in pla])}
    for step in ("review_claude", "review_google", "review_openai"):
        pol = [p["polished"]["judges"][step][1] for p in pairs.values() if "polished" in p and "plain" in p
               and p["polished"]["judges"][step][0] == "measured" and p["plain"]["judges"][step][0] == "measured"]
        pla = [p["plain"]["judges"][step][1] for p in pairs.values() if "polished" in p and "plain" in p
               and p["polished"]["judges"][step][0] == "measured" and p["plain"]["judges"][step][0] == "measured"]
        out[step] = {"pairs": len(pol), "mean_score_polished": round(sum(pol) / len(pol), 3) if pol else None,
                     "mean_score_plain": round(sum(pla) / len(pla), 3) if pla else None}
    return out


if __name__ == "__main__":
    sys.exit(main())
