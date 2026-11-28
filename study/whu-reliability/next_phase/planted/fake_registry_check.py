#!/usr/bin/env python3
"""Fake-citation keys checked by registry, not by held-text spans (advisor's ruling 2 on the freeze fork,
2026-11-28: a fake-citation key asserts ABSENCE, which no held-text span can show). $0: registry lookups only.

    python3 planted/fake_registry_check.py           the fake-citation items the Google key check dropped

THE STATUS RULE (as for every registry absence in WHU: two answering, none returning): a key passes when at least
two registries answer with a parsed reply and none returns the work. Asked of each planted work:
  Crossref     the DOI (a 404 is an answer with no record) and the title (query.bibliographic; a candidate
               "returns the work" only if title_match.check agrees)
  Europe PMC   DOI:"<doi>" and TITLE:"<title>"
  PubMed       the title (esearch, then esummary; a hit returns the work only if title_match.check agrees)
  Handle       https://doi.org/api/handles/<doi> (responseCode 100 or HTTP 404 = no such DOI)
A registry that does not answer is unavailable: the key stays dropped (never "absent"). Records, privately,
fake_registry_check.jsonl; prints the outcome per item. Requests carry the module's generic client name only.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "backend" / "scripts" / "whatholdsup"))
PRIVATE = Path.home() / "Projects" / "whu-study-private" / "planted"


def handle(doi: str) -> dict:
    import registries as RG
    ok, d, why = RG._json("https://doi.org/api/handles/" + doi)
    if not ok:
        return {"registry": "Handle", "answered": False, "parsed": False, "returns": False, "why": why}
    if d is None:                                   # HTTP 404 with no body: no such handle
        return {"registry": "Handle", "answered": True, "parsed": False, "returns": False, "why": why}
    code = d.get("responseCode")
    return {"registry": "Handle", "answered": True, "parsed": True, "returns": code == 1,
            "why": "responseCode %s" % code}


def check(it: dict) -> dict:
    import registries as RG
    import title_match as TM
    f = it["fake_source"]
    doi, title = f["doi"], f["title"]
    regs = []
    cw = RG.crossref_work(doi)
    ct = RG.crossref_title(title)
    c_hit = bool(cw.record) or any(TM.check(title, None, None, r)[0] for r in ct.records)
    regs.append({"registry": "Crossref", "answered": cw.answered or ct.answered, "parsed": ct.answered,
                 "returns": c_hit, "why": "%s; %s" % (cw.why[:80], ct.why[:80])})
    ed, et = RG.epmc_id("DOI", doi), RG.epmc_title(title)
    e_hit = bool(ed.record) or any(TM.check(title, None, None, r)[0] for r in et.records)
    regs.append({"registry": "Europe PMC", "answered": ed.answered or et.answered, "parsed": ed.answered or et.answered,
                 "returns": e_hit, "why": "%s; %s" % (ed.why[:80], et.why[:80])})
    pt = RG.pubmed_title(title)
    p_hit = any(TM.check(title, None, None, r)[0] for r in pt.records)
    regs.append({"registry": "PubMed", "answered": pt.answered, "parsed": pt.answered, "returns": p_hit,
                 "why": pt.why[:120]})
    regs.append(handle(doi))
    parsed = [r for r in regs if r["answered"] and r["parsed"]]
    unavailable = [r["registry"] for r in regs if not r["answered"]]
    returns = [r["registry"] for r in regs if r["returns"]]
    ok = len(parsed) >= 2 and not returns and not unavailable
    return {"item_id": it["item_id"], "doi": doi, "title": title, "registries": regs, "passed": ok,
            "why": ("%d registries answered with a parsed reply; none returns the work" % len(parsed)) if ok else
                   ("returned by %s" % ", ".join(returns) if returns else
                    "unavailable: %s" % ", ".join(unavailable) if unavailable else
                    "fewer than two parsed answers")}


def main() -> int:
    items = {json.loads(l)["item_id"]: json.loads(l) for l in
             (PRIVATE / "easy_items.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
    kc = [json.loads(l) for l in (PRIVATE / "keycheck.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    todo = [r["item_id"] for r in kc if r["type"] == "fake_citation" and r["verdict"] == "dropped"]
    out = [check(items[i]) for i in todo]
    (PRIVATE / "fake_registry_check.jsonl").write_text("".join(json.dumps(x) + "\n" for x in out), encoding="utf-8")
    for x in out:
        print(x["item_id"], "PASS" if x["passed"] else "FAIL", "-", x["why"])
        for r in x["registries"]:
            print("    %-10s answered=%s parsed=%s returns=%s %s" % (r["registry"], r["answered"], r["parsed"],
                                                                 r["returns"], r["why"][:100]))
    return 0


def apply() -> int:
    """Restore each item that passed: its keycheck.jsonl row becomes kept (the registry evidence named), and
    kept_items.jsonl is regenerated in key_check's order. A failed or unavailable item stays dropped."""
    import key_check as KC
    res = {json.loads(l)["item_id"]: json.loads(l) for l in
           (PRIVATE / "fake_registry_check.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
    rows = [json.loads(l) for l in (PRIVATE / "keycheck.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    for r in rows:
        x = res.get(r["item_id"])
        if x and x["passed"] and r["verdict"] == "dropped":
            r.update(verdict="kept", why="restored by registry (ruling 2 on the freeze fork): " + x["why"],
                     google_verdict="dropped", restored_by="fake_registry_check.py")
    (PRIVATE / "keycheck.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                                            encoding="utf-8")
    keep = {r["item_id"] for r in rows if r["verdict"] == "kept"}
    its = KC.items()
    (PRIVATE / "kept_items.jsonl").write_text("".join(json.dumps(i, ensure_ascii=False) + "\n" for i in its
                                                      if i["item_id"] in keep), encoding="utf-8")
    print(json.dumps({"kept": len(keep), "restored": sorted(i for i, x in res.items() if x["passed"]),
                      "still_dropped": sorted(i for i, x in res.items() if not x["passed"])}))
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    sys.exit(apply() if sys.argv[1:] == ["--apply"] else main())
