#!/usr/bin/env python3
"""The key check (advisor's ruling 4 on P235): every item's key is read by the Google judge against the held-text
spans it cites; any key it cannot confirm is dropped and counted, per type.

    python3 planted/key_check.py [--estimate]

Reads the private items (easy_items.jsonl by code, helper/items.jsonl by the planting helper). Code first checks
each key span: its text must equal the held text at its offsets (a mismatch drops the item, "span mismatch", with no
call). Then one gemini-4-argon call per remaining item (judge_google.client: the paid-tier preflight first), the
prompt prompts.KEYCHECK; a reply not exactly one JSON object is asked once more, then the item is dropped
("unusable reply"). Ledger issue whu-validity-sd-keycheck (the seeded-defect line). Writes, privately,
keycheck.jsonl (one row per item: verdict, why, cost) and kept_items.jsonl; prints the counts.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(ROOT / "backend" / "scripts" / "whatholdsup"))
PRIVATE = Path.home() / "Projects" / "whu-study-private" / "planted"
ISSUE = "whu-validity-sd-keycheck"
LINE_CAP = 89.0


def items() -> list[dict]:
    out = []
    for f in (PRIVATE / "easy_items.jsonl", PRIVATE / "helper" / "items.jsonl"):
        out += [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
    return out


def held(base: str) -> dict:
    return {p.stem: p.read_text(encoding="utf-8") for p in (PRIVATE / "bundle" / base / "sources").glob("*.txt")}


def span_problems(it: dict, h: dict) -> list[str]:
    bad = []
    for s in it.get("key_spans") or []:
        t = h.get(s.get("source"))
        if t is None or not isinstance(s.get("start"), int) or t[s["start"]:s["end"]] != s.get("text"):
            bad.append("%s@%s-%s" % (s.get("source"), s.get("start"), s.get("end")))
    if not it.get("key_spans"):
        bad.append("no key span")
    return bad


def prompt(it: dict) -> str:
    import prompts as PR
    return PR.KEYCHECK % {
        "label": it["label"], "key": it["key"],
        "old": "\n".join(e["old"] for e in it["edits"]), "new": "\n".join(e["new"] for e in it["edits"]),
        "spans": "\n\n".join("[%s, characters %d-%d] %s" % (s["source"], s["start"], s["end"], s["text"])
                             for s in it["key_spans"])}


def main(argv=None) -> int:
    a = list(sys.argv[1:] if argv is None else argv)
    import judge_google as JG
    import reply_json as RJ
    sp = __import__("importlib.util").util.spec_from_file_location("spend_ledger", ROOT / "backend/scripts/spend_ledger.py")
    S = __import__("importlib.util").util.module_from_spec(sp)
    sp.loader.exec_module(S)
    its = items()
    held_by = {b: held(b) for b in {i["base"] for i in its}}
    rows, todo = [], []
    for it in its:
        bad = span_problems(it, held_by[it["base"]])
        if bad:
            rows.append({"item_id": it["item_id"], "type": it["type"], "verdict": "dropped", "why": "span mismatch: "
                         + ", ".join(bad), "usd": 0.0})
        else:
            todo.append(it)
    if "--estimate" in a:
        n = sum(JG.approx_tokens(prompt(i)) for i in todo)
        print(json.dumps({"items": len(its), "span_mismatch": len(rows), "to_check": len(todo),
                          "tokens_in": n, "worst_usd": round(sum(JG.worst_usd(JG.approx_tokens(prompt(i)))
                                                                for i in todo), 4)}))
        return 0
    gc = JG.client()                                       # the paid-tier preflight, before any other Google call
    guard = JG.Guard(ISSUE, LINE_CAP)
    for it in todo:
        text = prompt(it)
        worst = JG.worst_usd(JG.approx_tokens(text))
        S.check_line_cap(ISSUE, worst)
        verdict, why, usd = "dropped", "unusable reply", 0.0
        for attempt in (1, 2):
            guard.take(worst)
            try:
                out, _u, cost, refused = JG.call(gc, text, ISSUE, "planted-keycheck")
            finally:
                guard.done(worst)
            usd += cost
            try:
                v = RJ.value(out, "object")
            except RJ.Invalid:
                continue
            c = str(v.get("confirms") or "").strip().lower()
            if c in ("yes", "no"):
                verdict = "kept" if c == "yes" else "dropped"
                why = str(v.get("why") or "")[:300] if c == "yes" else "not confirmed: " + str(v.get("why") or "")[:280]
                break
        rows.append({"item_id": it["item_id"], "type": it["type"], "verdict": verdict, "why": why,
                     "usd": round(usd, 6)})
    (PRIVATE / "keycheck.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                                            encoding="utf-8")
    keep = {r["item_id"] for r in rows if r["verdict"] == "kept"}
    (PRIVATE / "kept_items.jsonl").write_text("".join(json.dumps(i, ensure_ascii=False) + "\n" for i in its
                                                      if i["item_id"] in keep), encoding="utf-8")
    by = Counter((r["type"], r["verdict"]) for r in rows)
    print(json.dumps({"items": len(its), "kept": len(keep), "usd": round(sum(r["usd"] for r in rows), 4),
                      "by_type": {t: {"kept": by[(t, "kept")], "dropped": by[(t, "dropped")]}
                                  for t in sorted({r["type"] for r in rows})},
                      "dropped_why": Counter(r["why"].split(":")[0] for r in rows if r["verdict"] == "dropped")},
                     indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
