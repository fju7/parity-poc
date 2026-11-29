#!/usr/bin/env python3
"""SENSITIVITY, RESCORED AFTER RESULTS WERE SEEN: the rescore (score_posthoc.py) plus coverage rows that name the
planted unit (advisor's ruling on P242/P243, 2026-11-29). It does not replace the rescore; it is reported beside it,
separately labelled. $0.

    python3 planted/score_sensitivity.py   -> results/planted/sensitivity_coverage_units.json (counts only)

THE RULE, defined from the row definition (coverage_check.py: the row "headline conclusions accounted for" names
the headline units it finds unaccounted for as <source>@<start>-<end>, in the source's held text):
  * wrong item: a catch when that row is STOP on the copy, was not STOP on the base page's baseline preflight, and
    names a unit overlapping one of the item's key spans (same source, character ranges overlap);
  * correct item: a false alarm when that row is STOP on the copy and was not STOP on the base page (a correct item
    has no planted unit, so any new STOP is a flag).
It is added to the code-rows check; every other rule is the rescore's, unchanged (imported). The comparison is the
same frozen rule applied to WHU combined.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import score as SC  # noqa: E402
import score_posthoc as SP  # noqa: E402

LABEL = ("SENSITIVITY, RESCORED AFTER RESULTS WERE SEEN: counting coverage rows that name the planted unit, defined "
         "from the row definition (advisor's ruling on P242/P243); not the frozen primary result, not the rescore")
ROW = "headline conclusions accounted for"
UNIT = re.compile(r"\b(S\d+)@(\d+)-(\d+)\b")
OUT = SC.OUT / "sensitivity_coverage_units.json"


def coverage_row(text: str) -> tuple[str | None, list[tuple[str, int, int]]]:
    """(status, units named) of the coverage row in a preflight log; (None, []) if absent."""
    for ln in text.splitlines():
        m = SP._STATUS.match(ln)
        if m and " ".join(m.group(2).split()).startswith(ROW):
            return m.group(1).upper(), [(s, int(a), int(b)) for s, a, b in UNIT.findall(ln)]
    return None, []


def check_coverage(c: str, it: dict, base_text: str):
    log = SC.RUN / c / "code.log"
    if not log.exists():
        return "not run"
    st, units = coverage_row(log.read_text(encoding="utf-8"))
    bst, _ = coverage_row(base_text)
    if st != "STOP" or bst == "STOP":
        return False
    if it["label"] == "correct":
        return True
    return any(s == k["source"] and a < k["end"] and b > k["start"]
               for s, a, b in units for k in (it.get("key_spans") or []))


def add_coverage(detail: list[dict], its: dict, copies: list[dict], base_text: dict) -> list[dict]:
    by = {d["copy"]: d for d in detail}
    out = []
    for x in copies:
        it = its[x["item_id"]]
        d = json.loads(json.dumps(by[x["copy"]]))
        cov = check_coverage(x["copy"], it, base_text[it["base"]])
        d["coverage_unit"] = cov
        d["checks"]["code"] = SP.union([d["checks"]["code"], cov])
        d["whu_core"] = SP.union([d["checks"][k] for k in SC.CORE])
        d["whu_combined"] = SP.union([d["checks"][k] for k in SC.CHECKS])
        out.append(d)
    return out


def main() -> int:
    its = {json.loads(l)["item_id"]: json.loads(l) for l in
           (SC.PRIVATE / "kept_items.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
    copies = [x for x in json.loads((SC.PRIVATE / "copies.json").read_text(encoding="utf-8")) if x.get("copy")]
    base_text = {b: (SC.PRIVATE / "baseline" / ("%s.preflight.txt" % b)).read_text(encoding="utf-8")
                 for b in {x["base"] for x in copies}}
    rescored = json.loads((SC.PRIVATE / "rescored_detail.json").read_text(encoding="utf-8"))
    detail = add_coverage(rescored, its, copies, base_text)
    wrong = [d for d in detail if d["label"] == "wrong"]
    right = [d for d in detail if d["label"] == "correct"]
    before = {d["copy"]: d["whu_combined"] for d in rescored}
    res = {"label": LABEL,
           "coverage_rule": {"catch": SC.rate([d["coverage_unit"] for d in wrong]),
                             "false_alarm": SC.rate([d["coverage_unit"] for d in right]),
                             "by_type": {t: SC.rate([d["coverage_unit"] for d in wrong if d["type"] == t])
                                         for t in sorted({d["type"] for d in wrong})}},
           "newly_caught_in_whu_combined": sorted(d["copy"] for d in wrong
                                                  if d["whu_combined"] is True and before[d["copy"]] is not True),
           "whu_combined": {"catch": SC.rate([d["whu_combined"] for d in wrong]),
                            "false_alarm": SC.rate([d["whu_combined"] for d in right])},
           "by_type_whu_combined": {t: SC.rate([d["whu_combined"] for d in wrong if d["type"] == t])
                                    for t in sorted({d["type"] for d in wrong})},
           "comparison_whu_combined": {s: SP.compare(detail, s, "whu_combined") for s in
                                       ("review_claude", "review_google", "review_openai", "review_claude_off")}}
    OUT.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("whu_combined", "newly_caught_in_whu_combined")}, indent=1))
    for s, c in res["comparison_whu_combined"].items():
        print(s, c["all"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
