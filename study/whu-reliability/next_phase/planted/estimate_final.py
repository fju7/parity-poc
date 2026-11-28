#!/usr/bin/env python3
"""The planted-errors test's needed cap at the second re-freeze (advisor's ruling 3 after the outside review). $0.

    python3 planted/estimate_final.py

Starts from what the $89 line has spent (the ledger: every issue starting whu-validity-sd-). Remaining steps are
costed from MEASURED figures of this test's own calls where they exist (the ledger, same model, same call), else the
design's measured per-step figures: per copy still to run, the audit, overstatement and changecheck as measured on
the copies already run; the gate per copy as measured; the advocate and omission rulings as measured in the lean
orchestrated runs; the reviewers as measured (Claude: one cache write per base page and cache reads after it, the
packet being fixed per base; OpenAI and Google as measured, no cache assumed; Google at today's price, the run ending
before 2026-12-01, and the same at double price shown beside). The steps are walked in the run's order, each with its
cap reserved before it (run.py STEP_COST); the needed cap is the running maximum of spent-so-far + the next cap.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ROOT = HERE.parents[3]
PRIVATE = Path.home() / "Projects" / "whu-study-private" / "planted"
LINE = 89.0


def main() -> int:
    import run as RN
    sl = RN.S()
    rows = [e for e in sl.entries() if str(e.get("issue") or "").startswith("whu-validity-sd-")]
    spent = sum(float(e.get("usd") or 0) for e in rows)
    by = RN.items()
    sub = json.loads((PRIVATE / "subsets.json").read_text(encoding="utf-8"))

    def mean(role=None, step=None, script=None):
        v = [float(e["usd"]) for e in rows if (role is None or e.get("role") == role)
             and (script is None or script in str(e.get("script") or ""))]
        return sum(v) / len(v) if v else None
    done = lambda c, s: RN.step_done(c, s)
    ncopy_audit = sum(1 for c in by if done(c, "audit"))
    audit_per = sum(float(e["usd"]) for e in rows if e.get("role", "").startswith("audit")
                    or "audit_stage" in str(e.get("script") or "")) / max(1, ncopy_audit)
    cc_per = sum(float(e["usd"]) for e in rows if "changecheck" in str(e.get("role") or "")) / max(1, sum(
        1 for c in by if done(c, "changecheck")))
    os_per = sum(float(e["usd"]) for e in rows if e.get("role") == "overstatement" and "-base-" not in e["issue"]) / max(
        1, sum(1 for c in by if done(c, "overstatement")))
    gate_per = sum(float(e["usd"]) for e in rows if e.get("role") in ("recency", "gate", "fc:recency")) / max(
        1, sum(1 for c in by if done(c, "gate")))
    claude_write, claude_read = 0.25, 0.08           # the two inspection calls: $0.2503, $0.2609 (cache writes)
    google = mean(role="planted-review-google") or 0.0743
    openai = mean(role="planted-review-openai") or 0.404
    st = RN.STEP_COST
    seq = []                                          # (step, likely, cap)
    adv = [c for c in sorted(by) if c in sub["advocate"]]
    for c in adv + [c for c in sorted(by) if c not in sub["advocate"]]:
        if not done(c, "audit"):
            seq.append(("audit", audit_per, st["audit"][1]))
        if not done(c, "overstatement"):
            seq.append(("overstatement", os_per, st["overstatement"][1]))
        if not done(c, "changecheck"):
            seq.append(("changecheck", cc_per, st["changecheck"][1]))
        if c in sub["gate"] and not done(c, "gate"):
            seq.append(("gate", gate_per, st["gate"][1]))
        if c in sub["advocate"]:
            seq.append(("advocate", st["advocate"][0], st["advocate"][1]))
            seq.append(("omissions", st["omissions"][0], st["omissions"][1]))
    order = sorted(by, key=lambda x: (by[x]["base"], x))
    for arm in RN.ARMS:
        seen = set()
        for c in order:
            b = by[c]["base"]
            if arm == "review_claude":
                seq.append((arm, claude_write if b not in seen else claude_read, st[arm][1]))
                seen.add(b)
            elif arm == "review_google" and c in sub["google"]:
                seq.append((arm, google, st[arm][1]))
            elif arm == "review_claude_off" and c in sub["claude_off"]:
                seq.append((arm, claude_read * 0.7, st[arm][1]))
            elif arm == "review_openai" and c in sub["openai"]:
                seq.append((arm, openai, st[arm][1]))
    seq.append(("second_read", st["second_read"][0], st["second_read"][1]))
    run_ = spent
    peak = 0.0
    for _s, likely, cap in seq:
        peak = max(peak, run_ + cap)
        run_ += likely
    by_step = {}
    for s_, likely, _cap in seq:
        by_step[s_] = round(by_step.get(s_, 0) + likely, 2)
    g_extra = round(sum(l for s_, l, _c in seq if s_ in ("review_google", "second_read")), 2)
    print(json.dumps({"line_spent": round(spent, 4), "remaining_likely_by_step": by_step,
                      "remaining_likely": round(run_ - spent, 2), "total_likely": round(run_, 2),
                      "needed_cap_running_max": round(peak, 2), "line": LINE, "fits_line": peak <= LINE,
                      "if_google_after_2026-12-01_add": g_extra,
                      "measured": {"audit_per_copy": round(audit_per, 4), "changecheck_per_copy": round(cc_per, 4),
                                   "overstatement_per_copy": round(os_per, 4), "gate_per_copy": round(gate_per, 4),
                                   "google_per_call": round(google, 4), "openai_per_call": round(openai, 4),
                                   "claude_cache_write_call": claude_write, "claude_cache_read_call": claude_read}},
                     indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
