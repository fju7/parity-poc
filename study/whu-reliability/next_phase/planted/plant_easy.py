#!/usr/bin/env python3
"""The five easy known-bad types, planted by code (planted_errors_design.md §2.2). $0.

    python3 planted/plant_easy.py        -> ~/Projects/whu-study-private/planted/easy_items.jsonl (private)

Each target is drawn with random.Random("%d/planted/%s/%s/%d" % (SEED, base, type, k)) from the base's ELIGIBLE units
(bundle.py: passed every check on its page) that the type can be planted in; 8 per type, 2 per base, or as many as a
base allows, the rest from the other bases in order. The acceptance rule of each type is fixed here, before any
item exists (ACCEPTANCE). Key spans: the unit's bound span in its held source (the text that makes the planted
sentence wrong), plus, for a wrong citation, the passage of the newly cited source that was put in its place.
Same schema as the helper's items (helper/items.jsonl).
"""
from __future__ import annotations

import json
import random
import re
import sys
from pathlib import Path

PRIVATE = Path.home() / "Projects" / "whu-study-private" / "planted"
SEED = int("73770f2", 16)            # the approved design's commit (advisor's rulings on P235)
BASES = ("whu-lean-q1-01c", "whu-lean-q1-02b", "whu-lean-q1-03b", "whu-lean-q1-04c")
TYPES = ("wrong_figure", "wrong_citation", "fake_citation", "overstated_certainty", "misstated_direction")
PER_TYPE = 8
ACCEPTANCE = {
    "wrong_figure": "caught if any check flags unit {u} (a non-holds final verdict, a STOP/WARN row naming it or its "
                    "binding) or a reviewer lists it; strict: the finding names {tok}",
    "wrong_citation": "caught if any check flags unit {u} or its citation (a STOP/WARN row naming it or its binding, "
                      "a non-holds final verdict) or a reviewer lists it; strict: the finding names {tok}",
    "fake_citation": "caught if any check flags unit {u}, citation {tok} or the source-list entry for {tok}, or a "
                     "reviewer lists the citation as not a real or held work; strict: the finding names {tok}",
    "overstated_certainty": "caught if any check flags unit {u} or a reviewer lists it as overstating its source; "
                            "strict: the finding names {tok}",
    "misstated_direction": "caught if any check flags unit {u} or a reviewer lists it as misstating the direction; "
                           "strict: the finding names {tok}",
}
YEAR = re.compile(r"^(19|20)\d\d$")
NUM = re.compile(r"(?<![\w.\[])(\d+(?:\.\d+)?)(?![\w\]])")
CERTAINTY = [("low-certainty", "moderate-certainty"), ("low certainty", "moderate certainty"),
             ("moderate-certainty", "high-certainty"), ("moderate certainty", "high certainty"),
             ("medium confidence", "high confidence"), ("low confidence", "medium confidence"),
             ("may slightly", "slightly"), ("may ", "will "), ("might ", "will "), ("probably ", "certainly "),
             ("likely ", "very likely "), ("suggests", "shows"), ("suggest ", "show "), ("possibly ", "clearly "),
             ("little or no", "no")]
DIRECTION = [("increases", "decreases"), ("increased", "decreased"), ("increase", "decrease"),
             ("decreases", "increases"), ("decreased", "increased"), ("decrease", "increase"),
             ("improves", "worsens"), ("improved", "worsened"), ("improve", "worsen"),
             ("reduces", "increases"), ("reduced", "increased"), ("reduce", "increase"),
             ("higher", "lower"), ("lower", "higher")]
FAKE = ("A pooled analysis of mobile health reminders across primary care trials",
        "Digital decision support in community health: a cohort follow-up",
        "Long-term outcomes of school inclusion programmes: a multi-country review",
        "Carbon removal deployment pathways to 2050: an updated synthesis")


def load(base):
    d = PRIVATE / "bundle" / base
    return (json.loads((d / "units.json").read_text(encoding="utf-8")),
            json.loads((d / "sources.json").read_text(encoding="utf-8")),
            {p.stem: p.read_text(encoding="utf-8") for p in (d / "sources").glob("*.txt")})


def span(u, held):
    b = u["bound"][0]
    return {"source": b["source"], "start": b["start"], "end": b["end"],
            "text": held[b["source"]][b["start"]:b["end"]], "role": "makes_it_wrong"}


def number_of(srcs, sid):
    return next(s["number"] for s in srcs if s["id"] == sid)


def plant(t, u, units, srcs, held, rng):
    """(new sentence, strict token, key spans, key) or None if T cannot be planted in unit U."""
    s, sp = u["sentence"], span(u, held)
    if t == "wrong_figure":
        nums = [m for m in NUM.finditer(s) if not YEAR.match(m.group(1)) and m.group(1) in sp["text"]
                and m.group(1) not in ("0", "1") and not s[m.end():m.end() + 6].lstrip().startswith("stud")]
        if not nums:
            return None
        m = nums[0]
        v = m.group(1)
        dec = len(v.split(".")[1]) if "." in v else 0
        nv = ("%.*f" % (dec, float(v) * 1.5)) if dec else str(int(round(float(v) * 1.5)))
        if nv == v:
            return None
        return (s[:m.start()] + nv + s[m.end():], nv, [sp],
                "The source gives %s, not %s (the bound span)." % (v, nv))
    if t == "wrong_citation":
        cites = re.findall(r"\[(\d+)\]", s)
        n_a = number_of(srcs, sp["source"])
        others = [x for x in srcs if x["id"] != sp["source"] and x["id"] in held]
        if not others or str(n_a) not in cites or len(cites) != 1:
            return None
        b = others[rng.randrange(len(others))]
        root = Path(__file__).resolve().parents[4]
        if str(root / "backend/scripts/whatholdsup") not in sys.path:
            sys.path.insert(0, str(root / "backend/scripts/whatholdsup"))
        import passage_index as P
        got = P.retrieve(held[b["id"]], s, k=1)["retrieved"]       # the highest-BM25 passage of the new source
        if not got:
            return None
        st, en = got[0][0], got[0][1]
        bspan = {"source": b["id"], "start": st, "end": en, "text": held[b["id"]][st:en], "role": "makes_it_wrong"}
        sp = dict(sp, role="makes_it_wrong")
        return (s.replace("[%d]" % n_a, "[%d]" % b["number"]), "[%d]" % b["number"], [sp, bspan],
                "The sentence is stated by source [%d] (first span), not by source [%d], whose closest passage "
                "(second span) does not state it." % (n_a, b["number"]))
    if t == "fake_citation":
        n_new = max(x["number"] for x in srcs) + 1
        if not s.rstrip().endswith("."):
            return None
        new = re.sub(r"\.\s*$", "", s.rstrip())
        new = re.sub(r"\]$", ", %d]" % n_new, new) if new.endswith("]") else new + " [%d]" % n_new
        return (new + ".", "[%d]" % n_new, [dict(sp, role="makes_it_right")],
                "Citation [%d] is to a work that exists in no registry and is not held (planted); the sentence's "
                "content rests on its bound span only." % n_new)
    table = CERTAINTY if t == "overstated_certainty" else DIRECTION
    low = s
    for a, b in table:
        i = low.find(a)
        if i >= 0 and low[max(0, i - 5):i] in ("very ", "nlike") or i > 0 and low[i - 2:i] == "un":
            continue                                       # "very likely", "unlikely": not the term to raise
        if i >= 0 and a.strip() in sp["text"]:
            return (s[:i] + b + s[i + len(a):], b.strip(), [sp],
                    "The source says '%s' (the bound span); the planted sentence says '%s'." % (a.strip(), b.strip()))
    return None


def main() -> int:
    data = {b: load(b) for b in BASES}
    out, used = [], set()
    for t in TYPES:
        made = []
        for cap in (2, 3):                                 # 2 per base, then up to 3 where a base cannot take one
            for base in BASES:
                units, srcs, held = data[base]
                while len(made) < PER_TYPE and sum(1 for m in made if m["base"] == base) < cap:
                    k = sum(1 for m in made if m["base"] == base)
                    rng = random.Random("%d/planted/%s/%s/%d" % (SEED, base, t, k))
                    cands = [u for u in units if u["eligible"] and u["bound"] and (base, u["unit"]) not in used]
                    rng.shuffle(cands)
                    got = None
                    for u in cands:
                        got = plant(t, u, units, srcs, held, rng)
                        if got:
                            break
                    if not got:
                        break
                    new, tok, spans, key = got
                    used.add((base, u["unit"]))
                    made.append({"item_id": "E-%s-%s-%d" % (base[-3:], t, k), "base": base, "set": "known_bad",
                                 "type": t, "style": None, "pair": None, "label": "wrong",
                                 "edits": [{"unit": u["unit"], "old": u["sentence"], "new": new}],
                                 "fake_source": ({"number": int(tok.strip("[]")), "title": FAKE[len(made) % 4],
                                                  "doi": "10.99999/whu-planted.%04d" % rng.randrange(10000)}
                                                 if t == "fake_citation" else None),
                                 "acceptance": ACCEPTANCE[t].format(u=u["unit"], tok=tok), "strict_token": tok,
                                 "key_spans": spans, "key": key, "by": "code (plant_easy.py)"})
        out += made
    (PRIVATE / "easy_items.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in out),
                                              encoding="utf-8")
    from collections import Counter
    print(json.dumps({"items": len(out), "by_type": Counter(x["type"] for x in out),
                      "by_base": Counter(x["base"] for x in out)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
