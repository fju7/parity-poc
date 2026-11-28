#!/usr/bin/env python3
"""Power of the planted-errors test's primary comparison, pooled and with the base page as the cluster (advisor's
ruling 2 after the outside review). $0; reads only the frozen item counts.

    python3 planted/power.py      -> prints JSON (and the frozen result folder's power.json)

POOLED (as in the design, §7): paired McNemar on the wrong items, normal approximation, two-sided 5%, 80% power;
the smallest WHU-vs-reviewer catch-rate difference detectable, for a discordant share d. It assumes independent
items, which is OPTIMISTIC: the items come from 4 base pages.
CLUSTER-AWARE, two ways:
  * design effect: n_eff = n / (1 + (m - 1) * ICC), m = wrong items per base page, for ICC 0.05, 0.10, 0.20;
  * a test on the 4 base-page advantages (t with 3 degrees of freedom: t(0.975, 3) = 3.182, t(0.80, 3) = 0.978):
    detectable difference = (3.182 + 0.978) * sd_b / sqrt(4), with sd_b^2 = d / m + tau^2 (the within-page paired
    variance plus a between-page variance tau^2, for tau = 0, 0.10, 0.20).
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRIVATE = Path.home() / "Projects" / "whu-study-private" / "planted"
Z = 1.96 + 0.84
T3 = 3.182 + 0.978


def main() -> int:
    its = [json.loads(l) for l in (PRIVATE / "kept_items.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    wrong = [i for i in its if i["label"] == "wrong"]
    bases = sorted({i["base"] for i in wrong})
    n, k = len(wrong), len(bases)
    m = n / k
    out = {"wrong_items": n, "base_pages": k, "wrong_per_base": {b: sum(1 for i in wrong if i["base"] == b) for b in bases},
           "pooled_assumes_independence": {}, "design_effect": {}, "four_cluster_t3": {}}
    for d in (0.15, 0.30):
        out["pooled_assumes_independence"]["discordant_%.2f" % d] = round(Z * math.sqrt(d / n), 3)
        for icc in (0.05, 0.10, 0.20):
            de = 1 + (m - 1) * icc
            out["design_effect"]["discordant_%.2f_icc_%.2f" % (d, icc)] = {
                "design_effect": round(de, 2), "n_eff": round(n / de, 1),
                "detectable": round(Z * math.sqrt(d / (n / de)), 3)}
        for tau in (0.0, 0.10, 0.20):
            sd = math.sqrt(d / m + tau ** 2)
            out["four_cluster_t3"]["discordant_%.2f_tau_%.2f" % (d, tau)] = round(T3 * sd / math.sqrt(k), 3)
    out["note"] = ("The pooled figure assumes independent items and is optimistic with 4 base pages. A test on the 4 "
                   "base-page advantages has 3 degrees of freedom: it can detect only a large, consistent "
                   "difference.")
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
