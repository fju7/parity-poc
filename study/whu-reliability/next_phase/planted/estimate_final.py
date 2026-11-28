#!/usr/bin/env python3
"""The planted-errors test's final estimate, at the freeze (advisor's rulings on P235). $0.

    python3 planted/estimate_final.py

Same method as planted_errors_estimate.py (likely = measured means; cap = highest same-config x 2; Google at its
2026-12-01 price), but on the frozen items: their real count per subset and each copy's MEASURED reviewer input
(the base union, cached for Claude and OpenAI after the first copy of each base, plus the copy's extra passages and
its page), from reviewer_inputs.json. Prints JSON.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PRIVATE = Path.home() / "Projects" / "whu-study-private" / "planted"
PRICE = {"claude": {"in": 4.0, "cache_write": 5.0, "cache_read": 0.2, "out": 20.0},
         "openai": {"in": 10.0, "cached": 1.0, "out": 50.0}, "google": {"in": 4.0, "out": 20.0}}
OUT_LIKELY, OUT_WORST = 3000, 8000            # tokens; the reviewer's max_tokens is 8000


def chars(ranges: dict) -> int:
    return sum(b - a for v in ranges.values() for a, b in v)


def main() -> int:
    import run as RN
    by = RN.items()
    sub = json.loads((PRIVATE / "subsets.json").read_text(encoding="utf-8"))
    ri = json.loads((PRIVATE / "reviewer_inputs.json").read_text(encoding="utf-8"))
    base_tok = {k[5:]: chars(v["ranges"]) / 4 for k, v in ri.items() if k.startswith("base:")}
    seen = set()
    cost = {"claude": [0.0, 0.0], "google": [0.0, 0.0], "openai": [0.0, 0.0], "claude_off": [0.0, 0.0]}
    for c in sorted(by):
        b = by[c]["base"]
        extra = chars(ri[c]["extra_ranges"]) / 4 + len(RN.page_text(c)) / 4      # the copy's own page, measured
        base = base_tok[b]
        first = b not in seen
        seen.add(b)
        p = PRICE["claude"]
        claude_l = ((base * (p["cache_write"] if first else p["cache_read"])) + extra * p["in"] + OUT_LIKELY * p["out"]) / 1e6
        claude_w = ((base + extra) * p["cache_write"] + OUT_WORST * p["out"]) / 1e6 * 2
        cost["claude"][0] += claude_l
        cost["claude"][1] += claude_w
        if c in sub["claude_off"]:
            cost["claude_off"][0] += claude_l - OUT_LIKELY * 0.4 * p["out"] / 1e6
            cost["claude_off"][1] += claude_w
        if c in sub["google"]:
            g = PRICE["google"]
            cost["google"][0] += ((base + extra) * g["in"] + OUT_LIKELY * g["out"]) / 1e6
            cost["google"][1] += ((base + extra) * g["in"] + OUT_WORST * g["out"]) / 1e6 * 2
        if c in sub["openai"]:
            o = PRICE["openai"]
            cost["openai"][0] += (base * o["cached"] + extra * o["in"] + OUT_LIKELY * o["out"]) / 1e6
            cost["openai"][1] += ((base + extra) * o["in"] + OUT_WORST * o["out"]) / 1e6 * 2
    n = len(by)
    st = RN.STEP_COST
    whu = {"code": [0.0, 0.0],
           "audit": [n * st["audit"][0], n * st["audit"][1]],
           "overstatement": [n * st["overstatement"][0], n * st["overstatement"][1]],
           "changecheck": [n * st["changecheck"][0], n * st["changecheck"][1]],
           "gate": [len(sub["gate"]) * st["gate"][0], len(sub["gate"]) * st["gate"][1]],
           "advocate": [len(sub["advocate"]) * st["advocate"][0], len(sub["advocate"]) * st["advocate"][1]],
           "omissions": [len(sub["advocate"]) * st["omissions"][0], len(sub["advocate"]) * st["omissions"][1]],
           "baseline_overstatement": [4 * st["baseline_overstatement"][0], 4 * st["baseline_overstatement"][1]],
           "second_read": list(st["second_read"])}
    pieces = {**{"WHU " + k: v for k, v in whu.items()}, **{"reviewer " + k: v for k, v in cost.items()}}
    likely = round(sum(v[0] for v in pieces.values()), 2)
    worst = round(sum(v[1] for v in pieces.values()), 2)
    big = max(v[1] for k, v in st.items())
    print(json.dumps({"copies": n, "subsets": {k: len(v) for k, v in sub.items()},
                      "reviewer_input_tokens_by_base": {k: round(v) for k, v in base_tok.items()},
                      "pieces_likely_cap": {k: [round(v[0], 2), round(v[1], 2)] for k, v in pieces.items()},
                      "total_likely": likely, "total_worst_every_call_at_cap": worst,
                      "largest_next_step_cap": big, "needed_cap": round(likely + big, 2), "run_cap": RN.RUN_CAP,
                      "fits_run_cap": likely + big <= RN.RUN_CAP}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
