#!/usr/bin/env python3
"""The belief-holds-up page (Fred's decision of 2026-11-28 08:56 ET, relayed by the advisor; deviations.md).

When the premise's kill test finds the evidence agrees with the recorded belief (kill_condition_tested.result
"killed" with direction "confirms"), WHU publishes a page saying the belief holds up -- but ONLY if every component
statement of the recorded belief (each sentence of premise.json belief.statement) is matched by at least one page
sentence that is bound to a recorded, verified span for that component (kill_evidence.py; ruling 2 on P223-P229)
and has passed the overstatement check. Otherwise it is not this page: a normal full page, or Not Ready, as before.

WHICH SPAN BEARS ON WHICH COMPONENT is a recorded decision, never code's guess: the kill test names, for each
quotation, the belief sentence it bears on, copied exactly (orch/premise_reading.kill_spans; kill_condition_tested
.components). A record with no component mapping matches no component.

CONTENT, all checked like any page: the question restatement; the fixed heading HEADING and the fixed sentence
AGREES (code-written, generated, protected; never "proven", "confirmed" or "true"); for each component, the
component in COMPONENT_FRAME (generated from the record) followed by the bound, overstatement-checked full-page
sentence(s) that agree with it; the generated limits block and readers' list. Full-page sentences left off go off
the page (off_page_by OFF_BY); a finding only they stated is code's line coverage_check.BELIEF_STATE.

Distinct from the withdrawn premise page (premise_page.py, DO NOT PUBLISH): its own outcome label, record, fixed
wording and row; tests/test_whu_belief_page.py checks neither page's fixed wording can appear on the other.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

OK, BAD = "ok", "BLOCKED"
OUTCOME = "belief_holds_up"
ROW = "belief holds up: every component stated by a checked sentence"
RECORD = "belief_page.json"
OFF_BY = "belief_page"
HEADING = "This belief holds up"
AGREES = "The evidence we hold agrees with this belief."
COMPONENT_FRAME = "Belief component %d, as recorded: “%s”"
LEADS = (AGREES, "Belief component ")
FIXED = (HEADING, AGREES, "Belief component ", ", as recorded: “")
FORBIDDEN = ("proven", "confirmed", "true")


def marked(case: Path) -> dict | None:
    p = Path(case) / RECORD
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
    except ValueError:
        return {"unreadable": True}


def components(premise: dict) -> list[str]:
    import source_ledger as ledger
    belief = " ".join((((premise or {}).get("belief") or {}).get("statement") or "").split())
    return [" ".join(s.split()) for s in ledger.sentences(belief) if s.strip()]


def agrees(premise: dict) -> bool:
    """The kill test found the evidence agrees with the recorded belief."""
    t = (premise or {}).get("kill_condition_tested") or {}
    return (t.get("result") == "killed" and bool(t.get("by"))
            and ((premise or {}).get("direction") or {}).get("value") == "confirms")


def generated(premise: dict) -> list[dict]:
    """The page's own sentences, from premise.json (lean_sentences.generate): AGREES, then each component."""
    out = [{"kind": "belief_page", "source": None, "field": "belief_page.AGREES", "sentence": AGREES}]
    for i, c in enumerate(components(premise), 1):
        out.append({"kind": "belief_page", "source": None, "field": "premise.json belief.statement %d" % i,
                    "sentence": COMPONENT_FRAME % (i, c)})
    return out


def component_spans(premise: dict) -> dict[int, list[dict]]:
    """{component number: [recorded spans]} from kill_condition_tested.components (the recorded mapping)."""
    comps = components(premise)
    out: dict[int, list[dict]] = {i: [] for i in range(1, len(comps) + 1)}
    for c in ((premise or {}).get("kill_condition_tested") or {}).get("components") or []:
        text = " ".join(str(c.get("component") or "").split())
        if text in comps:
            out[comps.index(text) + 1].extend(x for x in c.get("spans") or [] if isinstance(x, dict))
    return out


def matches(premise: dict, rows: dict, held: dict, case: Path, on_page: set | None = None) -> dict[int, list[str]]:
    """{component number: [agreeing sentences]}: on-page body sentences bound on one of the component's recorded
    spans whose overstatement records all say they do not overstate."""
    import premise_page as PP
    from orch.page import norm
    out = {}
    for i, spans in component_spans(premise).items():
        got = []
        for x in spans:
            sp = {"source": x.get("source"), "at": list(x.get("offsets") or [0, 0])}
            for fp, r in PP.stating(rows, held, sp):
                s = norm(r.get("sentence") or "")
                if (on_page is None or s in on_page) and PP.overstatement_ok(case, s) and s not in got:
                    got.append(s)
        out[i] = got
    return out


# ---------------------------------------------------------------- the build (code only)

def build(ctx) -> dict:
    """Turn CTX's full page into the belief-holds-up page by code from the records. No model call."""
    import bindings as B
    import premise as PM
    import ruling as R
    import html as H
    import orchestrator as O
    from orch.page import Page, fingerprint, norm
    case, slug = ctx.case, ctx.slug
    premise = PM.load(slug) or {}
    held = R.held_texts(slug)
    doc_b = B.load(slug)
    rows = doc_b.get("bindings") or {}
    full = json.loads(ctx.page_json.read_text(encoding="utf-8"))
    blocks = full["blocks"]
    body = [norm(s) for b in blocks if b.get("tag") == "p" for s in b.get("sentences") or []]
    found = matches(premise, rows, held, case, set(body))
    kept = [s for i in sorted(found) for s in found[i]]

    def sec(name):
        return [b for b in blocks if b.get("section") == name]
    new = sec("question") + [{"tag": "h2", "section": "belief", "text": HEADING},
                             {"tag": "html", "section": "belief_agrees", "html": ""}]
    gen = generated(premise)
    for i, g in enumerate(gen[1:], 1):
        new.append({"tag": "html", "section": "belief_component_%d" % i, "html": ""})
        if found.get(i):
            new.append({"tag": "p", "section": "belief_component_%d" % i, "sentences": found[i]})
    new += sec("limits") + sec("readers") + sec("sources")
    page_doc = dict(full, blocks=new, kind=OUTCOME,
                    provenance={k: v for k, v in (full.get("provenance") or {}).items() if norm(k) in kept})
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    gone = set(body) - set(kept)
    for r in rows.values():
        if r.get("on_page") and not B.is_declaration_row(r) and norm(r.get("sentence") or "") in gone:
            r["on_page"], r["off_page_by"] = False, "%s:%s" % (OFF_BY, stamp)
    B.save(slug, doc_b)
    rec = {"built_at": stamp, "outcome": OUTCOME, "by": "code (belief_page.build; Fred's decision of 2026-11-28, "
           "relayed)", "from_page_sha256": hashlib.sha256(ctx.page.read_bytes()).hexdigest(),
           "components": {str(i): {"spans": component_spans(premise)[i], "sentences": [fingerprint(s) for s in v]}
                          for i, v in found.items()},
           "kept": [fingerprint(s) for s in kept], "dropped": len(gone)}
    (case / RECORD).write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    page = Page(page_doc)
    page.set_html("belief_agrees", "  <p>%s</p>\n" % H.escape(AGREES, quote=False))
    for i, g in enumerate(gen[1:], 1):
        page.set_html("belief_component_%d" % i, "  <p>%s</p>\n" % H.escape(g["sentence"], quote=False))
    page.save(ctx.page_json)
    ctx.page.write_text(O._render(ctx, page), encoding="utf-8")     # first: the readers' list reads this body
    O._rerender(ctx, Page.load(ctx.page_json))
    import quotations as Q
    q = Q.match_held(slug, ctx.page)
    return {"components": len(gen) - 1, "matched": sorted(i for i, v in found.items() if v),
            "unmatched": sorted(i for i, v in found.items() if not v), "kept": len(kept), "dropped": len(gone),
            "quotations_matched": q["matched"], "quotations_unmatched": len(q["unmatched"])}


# ---------------------------------------------------------------- the row

def preflight_rows(slug: str, page_sentences: list[str] | None = None) -> list[tuple[str, str, str]]:
    import bindings as B
    import kill_evidence as KE
    import premise as PM
    import ruling as R
    import source_store as store
    from orch.page import fingerprint, norm
    case = store.case_dir(slug)
    rec = marked(case)
    if rec is None:
        return []
    if rec.get("unreadable"):
        return [(ROW, BAD, "%s does not parse" % RECORD)]
    premise = PM.load(slug) or {}
    held = R.held_texts(slug)
    bad = []
    if not agrees(premise):
        bad.append("the kill test did not find the evidence agrees with the recorded belief (killed, direction "
                   "confirms)")
    kp = KE.problems((premise.get("kill_condition_tested") or {}), held)
    if kp:
        bad.append("the kill evidence is not fully recorded and verified: %s" % "; ".join(kp))
    ps = [norm(s) for s in (page_sentences if page_sentences is not None else B.page_sentences(slug))]
    pj = json.loads((case / "draft" / "page.json").read_text(encoding="utf-8"))
    if pj.get("kind") != OUTCOME:
        bad.append("draft/page.json is not marked %s" % OUTCOME)
    if any(b.get("section") in ("answer", "findings", "verdict") for b in pj.get("blocks") or []):
        bad.append("the page carries an answer or verdict section")
    found = matches(premise, B.load(slug).get("bindings") or {}, held, case, set(ps))
    comps = components(premise)
    unmatched = [i for i, v in found.items() if not v]
    if unmatched:
        nospan = [i for i in unmatched if not component_spans(premise)[i]]
        bad.append("%d of %d belief component(s) matched by no bound, overstatement-checked sentence (%s)%s"
                   % (len(unmatched), len(comps), ", ".join("%d: %r" % (i, comps[i - 1][:60]) for i in unmatched),
                      "; %d of them with no recorded span for the component" % len(nospan) if nospan else ""))
    body = [norm(s) for b in pj.get("blocks") or [] if b.get("tag") == "p" for s in b.get("sentences") or []]
    stray = [s for s in body if fingerprint(s) not in set(rec.get("kept") or [])]
    if stray:
        bad.append("%d prose sentence(s) the record does not list as kept (e.g. %r)" % (len(stray), stray[0][:80]))
    missing = [g["sentence"] for g in generated(premise) if norm(g["sentence"]) not in ps]
    if missing:
        bad.append("%d generated sentence(s) not on the page (e.g. %r)" % (len(missing), missing[0][:80]))
    if ps.count(AGREES) != 1:
        bad.append("%r is on the page %d time(s), not once" % (AGREES, ps.count(AGREES)))
    if bad:
        return [(ROW, BAD, "; ".join(bad))]
    return [(ROW, OK, "%d belief component(s), each stated by a bound, overstatement-checked sentence"
             % len(comps))]
