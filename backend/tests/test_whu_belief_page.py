"""The belief-holds-up page (Fred's decision of 2026-11-28 08:56 ET, relayed; belief_page.py). Offline: no model call."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
W = ROOT / "backend" / "scripts" / "whatholdsup"
sys.path.insert(0, str(W))

import belief_page as BP  # noqa: E402
import premise_page as PP  # noqa: E402

HELD = ("Intro text here. CDR cannot serve as a substitute for deep emissions reductions in any strategy. Middle. "
        "DACCS has not been deployed at scale and its biggest drawback is the cost. End.")
S1 = "CDR cannot serve as a substitute for deep emissions reductions in any strategy."
S2 = "DACCS has not been deployed at scale and its biggest drawback is the cost."
B1, B2 = "Removal can't replace cutting emissions.", "Machines remove a trivial amount at high cost."


def _span(q):
    a = HELD.index(q)
    return {"source": "S001", "offsets": [a, a + len(q)],
            "span_sha256": hashlib.sha256(q.encode("utf-8")).hexdigest()}


PREMISE = {"belief": {"statement": B1 + " " + B2}, "direction": {"value": "confirms"},
           "kill_condition_tested": {"result": "killed", "by": "m", "note": "Agrees (S001).",
                                     "evidence_all": [_span(S1), _span(S2)],
                                     "components": [{"component": B1, "spans": [_span(S1)]},
                                                    {"component": B2, "spans": [_span(S2)]}]}}
E1 = "The report says removal cannot substitute for deep emission cuts [1]."
E2 = "Direct air capture has not been deployed at scale and is costly [1]."


def test_the_fixed_wording_never_says_proven_confirmed_or_true():
    for s in (BP.HEADING, BP.AGREES, BP.COMPONENT_FRAME):
        assert not any(w in s.lower().split() for w in BP.FORBIDDEN)
    assert BP.HEADING == "This belief holds up" and BP.AGREES == "The evidence we hold agrees with this belief."


def test_neither_pages_fixed_wording_can_appear_on_the_other():
    belief_texts = [g["sentence"] for g in BP.generated(PREMISE)] + [BP.HEADING]
    premise_texts = [g["sentence"] for g in PP.premise_sentences(PREMISE)] + list(PP.HEADINGS)
    for f in BP.FIXED + BP.LEADS:
        assert not any(f in t for t in premise_texts), f
    for f in PP.LEADS + (PP.CONCLUSION, PP.BELIEF_FRAME.split("%s")[0]) + tuple(PP.HEADINGS):
        assert not any(f in t for t in belief_texts), f
    assert BP.OUTCOME != "premise_page" and BP.RECORD != PP.RECORD and BP.ROW != PP.ROW


def test_the_generated_sentences_are_frames_and_one_sentence_each():
    import lean_sentences as LS
    got = BP.generated(PREMISE)
    assert [g["sentence"] for g in got] == [BP.AGREES, "Belief component 1, as recorded: “%s”" % B1,
                                           "Belief component 2, as recorded: “%s”" % B2]
    assert all(LS.is_framed(g["sentence"]) and LS._one_sentence(g["sentence"]) for g in got)


def test_the_mapping_is_the_recorded_one_only():
    assert {i: len(v) for i, v in BP.component_spans(PREMISE).items()} == {1: 1, 2: 1}
    bare = dict(PREMISE, kill_condition_tested=dict(PREMISE["kill_condition_tested"], components=[]))
    assert BP.component_spans(bare) == {1: [], 2: []}            # no recorded mapping, no match: never guessed


def test_agrees_needs_killed_and_confirms():
    assert BP.agrees(PREMISE)
    assert not BP.agrees(dict(PREMISE, direction={"value": "narrows"}))


def test_the_off_page_state_is_the_belief_pages():
    import coverage_check as C
    assert C._off_state(["belief_page:t"]) == C.BELIEF_STATE and C.BELIEF_STATE not in C.COUNTED
    assert C.BELIEF_TAIL != C.PREMISE_TAIL


def test_premise_reading_records_which_component_each_span_bears_on():
    from orch import premise_reading as PR
    r = {"kill_quotes": [{"source": "S001", "quote": S1, "component": B1},
                         {"source": "S001", "quote": S2, "component": "a sentence the belief does not have"}],
         "kill_note": "(S001)"}
    spans, why = PR.kill_spans(r, {"S001": HELD})
    got = PR.components_of(r, spans, PREMISE["belief"]["statement"])
    assert why == "" and [c["component"] for c in got] == [B1] and len(got[0]["spans"]) == 1


@pytest.fixture
def case(tmp_path, monkeypatch):
    import bindings as B
    import premise as PM
    import ruling as R
    import source_store as store
    from orch.page import fingerprint
    c = tmp_path / "WHU-OT1-99-whu-x"
    (c / "draft").mkdir(parents=True)
    (c / "rulings").mkdir()
    monkeypatch.setattr(store, "case_dir", lambda slug: c)
    monkeypatch.setattr(PM, "load", lambda slug: PREMISE)
    monkeypatch.setattr(R, "held_texts", lambda slug: {"S001": HELD})
    rows = {"a": {"sentence": E1, "source_id": "S001", "on_page": True, "span": S1},
            "b": {"sentence": E2, "source_id": "S001", "on_page": True, "span": S2}}
    monkeypatch.setattr(B, "load", lambda slug: {"bindings": rows})
    (c / BP.RECORD).write_text(json.dumps({"kept": [fingerprint(E1), fingerprint(E2)]}))
    (c / "draft" / "page.json").write_text(json.dumps({"kind": BP.OUTCOME, "blocks": [
        {"tag": "p", "section": "belief_component_1", "sentences": [E1]},
        {"tag": "p", "section": "belief_component_2", "sentences": [E2]}]}))
    (c / "rulings" / "overstatement.jsonl").write_text("".join(
        json.dumps({"sentence": s, "sentence_sha": fingerprint(s), "verdict": "no"}) + "\n" for s in (E1, E2)))
    page = [g["sentence"] for g in BP.generated(PREMISE)] + [E1, E2]
    return c, page


def test_every_component_stated_and_checked_passes(case):
    c, page = case
    (row,) = BP.preflight_rows("whu-x", page)
    assert row[1] == BP.OK, row


def test_a_component_with_no_checked_sentence_stops_it(case):
    c, page = case
    from orch.page import fingerprint
    (c / "rulings" / "overstatement.jsonl").write_text(
        json.dumps({"sentence": E1, "sentence_sha": fingerprint(E1), "verdict": "no"}) + "\n"
        + json.dumps({"sentence": E2, "sentence_sha": fingerprint(E2), "verdict": "yes"}) + "\n")
    (row,) = BP.preflight_rows("whu-x", page)
    assert row[1] == BP.BAD and "1 of 2 belief component(s)" in row[2] and "2: 'Machines" in row[2]


def test_an_unrecorded_mapping_stops_it(case, monkeypatch):
    import premise as PM
    c, page = case
    bare = dict(PREMISE, kill_condition_tested=dict(PREMISE["kill_condition_tested"], components=[]))
    monkeypatch.setattr(PM, "load", lambda slug: bare)
    (row,) = BP.preflight_rows("whu-x", page)
    assert "2 of 2" in row[2] and "no recorded span for the component" in row[2]


def test_a_kill_note_citing_an_unrecorded_source_stops_it(case, monkeypatch):
    import premise as PM
    c, page = case
    p = dict(PREMISE, kill_condition_tested=dict(PREMISE["kill_condition_tested"], note="(S001), (S004)"))
    monkeypatch.setattr(PM, "load", lambda slug: p)
    (row,) = BP.preflight_rows("whu-x", page)
    assert "S004 with no recorded, verified span" in row[2]


def test_a_full_page_has_no_belief_row(case):
    c, page = case
    (c / BP.RECORD).unlink()
    assert BP.preflight_rows("whu-x", page) == []
