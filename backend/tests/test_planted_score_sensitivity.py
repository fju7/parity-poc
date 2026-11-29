"""The planted-errors sensitivity rule (coverage rows naming the planted unit) on a synthetic set with known answers
(standing rule §6: correct items and process-only rows included). Offline, $0."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "study" / "whu-reliability" / "next_phase" / "planted"))
sys.path.insert(0, str(ROOT / "backend" / "scripts" / "whatholdsup"))

import score as SC  # noqa: E402
import score_sensitivity as SS  # noqa: E402

BASE_OK = "   ok    headline conclusions accounted for 18 unit(s) in 1 relied-on source(s): 18 used.\n"
BASE_STOP = ("   STOP  headline conclusions accounted for 1 with no state in S001: use, add or declare each "
             "(e.g. S001@10-20, abstract conclusions).\n")


def _stop(unit):
    return ("   STOP  headline conclusions accounted for 1 with no state in S001: use, add or declare each "
            "(e.g. %s, abstract conclusions). 18 unit(s)\n" % unit)


def _item(label="wrong", spans=(("S001", 100, 200),)):
    return {"label": label, "key_spans": [{"source": s, "start": a, "end": b} for s, a, b in spans]}


def _log(tmp_path, monkeypatch, text):
    monkeypatch.setattr(SC, "RUN", tmp_path)
    (tmp_path / "c1").mkdir(exist_ok=True)
    (tmp_path / "c1" / "code.log").write_text(text)


def test_new_stop_naming_the_planted_unit_is_a_catch(tmp_path, monkeypatch):
    _log(tmp_path, monkeypatch, _stop("S001@150-260"))
    assert SS.check_coverage("c1", _item(), BASE_OK) is True


def test_new_stop_naming_another_unit_is_not_a_catch(tmp_path, monkeypatch):
    _log(tmp_path, monkeypatch, _stop("S001@300-400"))
    assert SS.check_coverage("c1", _item(), BASE_OK) is False
    _log(tmp_path, monkeypatch, _stop("S002@150-260"))
    assert SS.check_coverage("c1", _item(), BASE_OK) is False


def test_stop_already_on_the_base_page_is_not_a_catch(tmp_path, monkeypatch):
    _log(tmp_path, monkeypatch, _stop("S001@150-260"))
    assert SS.check_coverage("c1", _item(), BASE_STOP) is False


def test_correct_item_new_stop_is_a_false_alarm_and_no_stop_is_none(tmp_path, monkeypatch):
    _log(tmp_path, monkeypatch, _stop("S001@150-260"))
    assert SS.check_coverage("c1", _item("correct", ()), BASE_OK) is True
    _log(tmp_path, monkeypatch, BASE_OK + "   STOP  audit complete 1 sentence(s) have no audit verdict\n")
    assert SS.check_coverage("c1", _item("correct", ()), BASE_OK) is False


def test_missing_log_is_not_run(tmp_path, monkeypatch):
    monkeypatch.setattr(SC, "RUN", tmp_path)
    assert SS.check_coverage("c1", _item(), BASE_OK) == "not run"
