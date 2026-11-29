"""The planted-errors post-hoc scorer on a synthetic set with known answers (the standing rule adopted 2026-11-29:
before any freeze the scoring code scores a small synthetic set exactly -- correct items and process-only rows
included). Offline, $0."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "study" / "whu-reliability" / "next_phase" / "planted"))
sys.path.insert(0, str(ROOT / "backend" / "scripts" / "whatholdsup"))

import score as SC  # noqa: E402
import score_posthoc as SP  # noqa: E402

EDIT = "The review found that reminders increased attendance by 40 percent [1]."
BASE = "   STOP  audit complete           1 sentence(s) have no audit verdict (e.g. 'Something else entirely here')\n"


def _item(label="wrong", new=EDIT):
    return {"base": "whu-x", "type": "wrong_figure", "label": label, "strict_token": None,
            "edits": [{"unit": "u1", "old": "old sentence here for the test", "new": new}], "key_spans": []}


def _log(tmp_path, monkeypatch, text):
    monkeypatch.setattr(SC, "RUN", tmp_path)
    (tmp_path / "c1").mkdir(exist_ok=True)
    (tmp_path / "c1" / "code.log").write_text(text)


def test_every_label_is_classified_finding_or_process():
    assert {v["class"] for v in SP.CLASSES.values()} == {"FINDING", "PROCESS"}
    assert SP.CLASSES["audit complete"]["class"] == "PROCESS"
    assert SP.CLASSES["figures in held documents"]["class"] == "FINDING"


def test_a_process_row_naming_the_edit_is_not_a_catch(tmp_path, monkeypatch):
    _log(tmp_path, monkeypatch, BASE + "   STOP  audit complete           1 sentence(s) have no audit verdict on "
         "their current wording (e.g. '%s')\n" % EDIT[:60])
    assert SP.check_code("c1", _item(), BASE) is False


def test_a_finding_row_naming_the_edit_is_a_catch(tmp_path, monkeypatch):
    _log(tmp_path, monkeypatch, BASE + "   STOP  figures in held documents 1 figure(s) on the page in no held "
         "document: %s\n" % EDIT[:60])
    assert SP.check_code("c1", _item(), BASE) is True


def test_a_finding_row_already_in_the_baseline_is_not_a_catch(tmp_path, monkeypatch):
    row = "   STOP  figures in held documents 1 figure(s) in no held document: %s\n" % EDIT[:60]
    _log(tmp_path, monkeypatch, BASE + row)
    assert SP.check_code("c1", _item(), BASE + row) is False


def test_a_correct_item_with_only_process_rows_is_no_false_alarm(tmp_path, monkeypatch):
    _log(tmp_path, monkeypatch, BASE + "   STOP  changed sentences reviewed the page has changed: %s\n"
         "   warn  sentences still to revalidate 1 of 2: %s\n" % (EDIT[:60], EDIT[:60]))
    assert SP.check_code("c1", _item("correct"), BASE) is False


def test_the_changecheck_reads_findings(tmp_path, monkeypatch):
    monkeypatch.setattr(SC, "RUN", tmp_path)
    (tmp_path / "c1").mkdir()
    (tmp_path / "c1" / "changecheck.json").write_text("{}")
    case = tmp_path / "case"
    case.mkdir()
    (case / "change-reviews.json").write_text(json.dumps({"reviews": [
        {"findings": []}, {"findings": [{"sentence": EDIT, "kind": "CONTRADICTION"}]}]}))
    assert SP.check_changecheck(case, _item(), "c1") is True
    (case / "change-reviews.json").write_text(json.dumps({"reviews": [{"findings": []}]}))
    assert SP.check_changecheck(case, _item(), "c1") is False


def test_union_is_any_true_and_never_hides_an_unmeasured_check():
    assert SP.union([False, True, "not run"]) is True
    assert SP.union([False, "unmeasured"]) == "unmeasured"
    assert SP.union([False, False, "not run"]) is False
    assert SP.union(["not run"]) == "not run"


def test_a_matched_threshold_compares_on_known_scores():
    detail = []
    for i, (lab, w, s) in enumerate([("wrong", True, 0.9), ("wrong", True, 0.1), ("wrong", False, 0.8),
                                     ("correct", False, 0.0), ("correct", False, 0.2)]):
        detail.append({"label": lab, "copy_base": "b1", "whu_combined": w,
                       "judges": {"review_claude": ("measured", s)}})
    got = SP.compare(detail, "review_claude", "whu_combined")
    assert got["whu_false_alarm"]["rate"] == 0.0 and got["threshold_matched"] > 0.2
    assert got["all"]["pairs"] == 3 and got["all"]["whu"] == round(2 / 3, 3) and got["all"]["reviewer"] == round(2 / 3, 3)
