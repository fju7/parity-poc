"""Ruling 2 on P223-P229: the kill test records every span its decision relies on, each verified; the note names no
source without one (orch/premise_reading.kill_spans; kill_evidence.py). Offline."""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend" / "scripts" / "whatholdsup"))

import kill_evidence as KE  # noqa: E402
from orch import premise_reading as PR  # noqa: E402

HELD = {"S003": "x " * 5 + "Countries propose to expand land-based removals but not novel methods at scale." + " y" * 5,
        "S005": "a " * 5 + "DACCS has not been deployed, and its biggest drawback is the cost of capture." + " b" * 5}
Q3 = {"source": "S003", "quote": "Countries propose to expand land-based removals but not novel methods at scale."}
Q5 = {"source": "S005", "quote": "DACCS has not been deployed, and its biggest drawback is the cost of capture."}


def test_every_cited_source_needs_a_verified_span():
    spans, why = PR.kill_spans({"kill_quotes": [Q5, Q3], "kill_note": "Negligible (S005); land-based plans (S003)."},
                               HELD)
    assert why == "" and [x["source"] for x in spans] == ["S005", "S003"]


def test_a_note_naming_a_source_without_a_span_is_refused():
    spans, why = PR.kill_spans({"kill_quotes": [Q5], "kill_note": "Negligible (S005); plans (S003), growth (S004)."},
                               HELD)
    assert spans is None and "S003, S004" in why


def test_a_quote_not_in_the_held_text_is_refused():
    spans, why = PR.kill_spans({"kill_quotes": [Q5, {"source": "S003", "quote": "words the source never wrote here"}],
                                "kill_note": "(S005), (S003)"}, HELD)
    assert spans is None and "not verbatim" in why


def test_an_old_single_quote_reply_is_a_list_of_one():
    spans, why = PR.kill_spans({"kill_quote": Q5, "kill_note": "Negligible (S005)."}, HELD)
    assert why == "" and len(spans) == 1


def _rec(q):
    sp = PR._verified(q, HELD)
    return sp


def test_the_row_passes_a_complete_record():
    t = {"result": "killed", "by": "m", "note": "(S005) and (S003)", "evidence_all": [_rec(Q5), _rec(Q3)]}
    assert KE.problems(t, HELD) == []


def test_the_row_stops_on_04is_shape():
    """04i: one span (S005), a note leaning on S003 and S004 too."""
    t = {"result": "killed", "by": "m", "note": "Novel removal negligible (S005), plans (S003), growth (S004).",
         "evidence": _rec(Q5)}
    assert KE.problems(t, HELD) == ["the kill note names S003, S004 with no recorded, verified span"]


def test_the_row_stops_on_a_span_that_no_longer_matches():
    r = _rec(Q5)
    r = dict(r, span_sha256=hashlib.sha256(b"other").hexdigest())
    assert "does not match" in KE.problems({"note": "(S005)", "evidence": r}, HELD)[0]
