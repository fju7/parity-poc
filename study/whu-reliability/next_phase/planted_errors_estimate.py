#!/usr/bin/env python3
"""The planted-errors test's cost estimate and power (planted_errors_design.md §6-§7). $0: reads the ledger only.

Every per-call figure is measured from backend/data/spend/ledger.jsonl (same config: the model and the kind of run),
the caps follow standing rule 2 (highest same-config measured figure x 2; a call type never measured uses a token
count x price instead, also x 2), and Google's figures are doubled for its 2026-12-01 price (the test runs after it).
"likely" = the measured MEAN per call x the planned calls; "worst" = every call at its CAP (bound). Prints JSON.

    python3 study/whu-reliability/next_phase/planted_errors_estimate.py
"""
from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LEDGER = ROOT / "backend" / "data" / "spend" / "ledger.jsonl"
GOOGLE_DEC = 2.0             # gemini-4-argon from 2026-12-01: $4 / $20 per million (spend_ledger.PRICES)
MARGIN = 2.0                 # standing rule 2

# ---------------------------------------------------------------- the design's sizes (§7)
SETS = {"known_bad": 72, "hard_benign": 32, "style_pairs": 24}       # items; style pairs = 12 contents x 2 styles
N_ITEMS = sum(SETS.values())
SUBSETS = {"gate": 16, "advocate_omissions_copies": 12, "openai_judge": 64, "google_judge": 128, "effort_ablation": 48}
# The recommended cut (§6): Google on a 64-item and OpenAI on a 32-item nested subset, stratified by type, and the
# advocate + omission rulings on 8 copies.
RECOMMENDED = dict(SUBSETS, openai_judge=32, google_judge=64, advocate_omissions_copies=8)

# ---------------------------------------------------------------- the reviewer call (never measured: token count x price)
REVIEW_IN = 30_000           # page (<= 8k tokens) + the passages WHU's audit received for it (bound + top-k)
REVIEW_IN_WORST = 40_000
REVIEW_OUT = 3_000           # ~750 visible tokens x 4 (P219: billed output runs ~4x the visible text on Claude)
REVIEW_OUT_WORST = 6_000
PRICE = {"claude": {"in": 4.0, "cache_write": 5.0, "cache_read": 0.2, "out": 20.0},          # claude-opus-5-5
         "openai": {"in": 10.0, "cached": 1.0, "out": 50.0},                                 # gpt-6-astra (judge_m1)
         "google": {"in": 4.0, "out": 20.0}}                                                # gemini-4-argon, Dec


def ledger():
    return [json.loads(l) for l in LEDGER.read_text(encoding="utf-8").splitlines() if l.strip()]


def measured(rows):
    """{name: (mean, highest, n)} per call (or per step for whole-stage figures), same config."""
    orch = [r for r in rows if (r.get("issue") or "").startswith("whu-lean-orch-t1-q1-")]
    out = {}

    def calls(site, model):
        u = [float(r.get("usd") or 0) for r in orch if (r.get("call_site") or r.get("role")) == site
             and r.get("model") == model]
        return (sum(u) / len(u), max(u), len(u)) if u else (0.0, 0.0, 0)
    out["audit_unit"] = (0.0077, 0.0077, 34)          # stage_cap.per_unit("audit"): highest per-unit, P114 (02b)
    m, h, n = calls("overstatement", "gemini-4-argon")
    out["overstatement_call"] = (m * GOOGLE_DEC, h * GOOGLE_DEC, n)
    m, h, n = calls("changecheck", "claude-sonnet-4-6")
    m2, h2, n2 = calls("fc:changecheck", "claude-sonnet-4-6")
    out["changecheck_call"] = (max(m, m2), max(h, h2), n + n2)
    steps = defaultdict(lambda: defaultdict(float))
    for r in orch:
        steps[r["issue"]][r.get("step") or "?"] += float(r.get("usd") or 0)
    for st in ("gate", "advocate", "omissions"):
        v = [s[st] for iss, s in steps.items() if st in s and iss[-3:] in ("04g", "04h", "04i")]
        out[st + "_step"] = (sum(v) / len(v), max(v), len(v))
    return out


def reviewer():
    """(likely, cap) per call for each judge's page-level review: a call type never measured, so its cap is the
    token-count estimate x MARGIN (standing rule 2)."""
    c, o, g = PRICE["claude"], PRICE["openai"], PRICE["google"]
    likely = {"claude": (REVIEW_IN * c["cache_read"] + 2000 * c["in"] + REVIEW_OUT * c["out"]) / 1e6,
              "openai": (REVIEW_IN * o["cached"] + 2000 * o["in"] + REVIEW_OUT * o["out"]) / 1e6,
              "google": ((REVIEW_IN + 2000) * g["in"] + REVIEW_OUT * g["out"]) / 1e6}
    worst = {"claude": (REVIEW_IN_WORST * c["cache_write"] + REVIEW_OUT_WORST * c["out"]) / 1e6,
             "openai": (REVIEW_IN_WORST * o["in"] + REVIEW_OUT_WORST * o["out"]) / 1e6,
             "google": (REVIEW_IN_WORST * g["in"] + REVIEW_OUT_WORST * g["out"]) / 1e6}
    return likely, {k: v * MARGIN for k, v in worst.items()}


def pieces(m, sub=SUBSETS):
    rl, rc = reviewer()
    au, ov, cc = m["audit_unit"], m["overstatement_call"], m["changecheck_call"]
    core_l = 6 * au[0] + 3 * ov[0] + cc[0]                      # per copy: ~6 units re-read, 3 pairs, 1 changecheck
    core_w = 30 * au[1] * MARGIN + 6 * ov[1] * MARGIN + cc[1] * MARGIN
    adv_l = m["advocate_step"][0] + m["omissions_step"][0]
    adv_w = (m["advocate_step"][1] + m["omissions_step"][1]) * MARGIN
    out = {
        "WHU core battery (code rows $0, incremental audit, overstatement, changecheck), every item":
            (N_ITEMS, core_l, core_w),
        "WHU gate (fact-check), designated subset": (sub["gate"], m["gate_step"][0], m["gate_step"][1] * MARGIN),
        "WHU advocate + omission rulings, designated copies (two hard defects per copy)":
            (sub["advocate_omissions_copies"], adv_l, adv_w),
        "LLM-alone reviewer, Claude (claude-opus-5-5), every item": (N_ITEMS, rl["claude"], rc["claude"]),
        "LLM-alone reviewer, Google (gemini-4-argon, Dec prices)": (sub["google_judge"], rl["google"], rc["google"]),
        "LLM-alone reviewer, OpenAI (gpt-6-astra)": (sub["openai_judge"], rl["openai"], rc["openai"]),
        "Effort ablation: Claude reviewer with reasoning off": (sub["effort_ablation"], rl["claude"] * 0.6,
                                                               rc["claude"]),
        "Second reading of the 75 recorded NOT_MATERIAL judgements (second_read_cost.md, Dec)":
            (1, 75 * 0.0166, 75 * 0.042),
    }
    return {k: {"n": n, "per_item_likely": round(l, 4), "per_item_cap": round(w, 4), "likely": round(n * l, 2),
                "worst": round(n * w, 2)} for k, (n, l, w) in out.items()}


def power():
    z = 1.96 + 0.84                                            # two-sided 5%, 80% power

    def half_width(n, p):
        return round(1.96 * math.sqrt(p * (1 - p) / n), 3)

    def mcnemar_detectable(n, discordant):                     # paired difference detectable, normal approximation
        return round(z * math.sqrt(discordant / n), 3)

    return {
        "known_bad, all types (n=72): 95% half-width of a catch rate near 0.7": half_width(72, 0.7),
        "per type (n=8): 95% half-width near 0.7": half_width(8, 0.7),
        "hard_benign (n=32): 95% half-width of a false-alarm rate near 0.1": half_width(32, 0.1),
        "WHU vs LLM-alone, paired on the 72 known-bad, discordant share 0.30: smallest difference detected":
            mcnemar_detectable(72, 0.30),
        "the same, discordant share 0.15": mcnemar_detectable(72, 0.15),
        "style leniency, paired on 12 contents, discordant share 0.40: smallest difference detected":
            mcnemar_detectable(12, 0.40),
        "per check, the 4 hard types pooled (n=32), discordant 0.30": mcnemar_detectable(32, 0.30),
    }


def largest_call_cap(rows) -> float:
    """The largest single next-call reservation: the highest measured per call of the gate, advocate and omission
    call sites (same config) x MARGIN, or a reviewer call's cap, whichever is largest."""
    orch = [r for r in rows if (r.get("issue") or "").startswith("whu-lean-orch-t1-q1-")]
    hi = 0.0
    for r in orch:
        site = r.get("call_site") or r.get("role") or ""
        if site.startswith(("fc:recency", "fc:advocate", "advocate:", "ruling")):
            hi = max(hi, float(r.get("usd") or 0))
    return max(hi * MARGIN, max(reviewer()[1].values()))


def config(m, sub, big):
    p = pieces(m, sub)
    tot_l = round(sum(x["likely"] for x in p.values()), 2)
    return {"subsets": sub, "pieces": p, "total_likely": tot_l,
            "total_worst_every_call_at_cap": round(sum(x["worst"] for x in p.values()), 2),
            "needed_cap_likely_plus_largest_next_call": round(tot_l + big, 2), "fits_89": tot_l + big <= 89}


def main() -> int:
    rows = ledger()
    m = measured(rows)
    big = largest_call_cap(rows)
    print(json.dumps({"measured_per_call_mean_highest_n": {k: [round(v[0], 4), round(v[1], 4), v[2]]
                                                           for k, v in m.items()},
                      "items": SETS, "largest_single_call_cap": round(big, 4), "line": 89,
                      "full_design": config(m, SUBSETS, big), "recommended_cut": config(m, RECOMMENDED, big),
                      "power": power()}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
