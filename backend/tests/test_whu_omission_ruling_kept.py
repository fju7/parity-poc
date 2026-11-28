"""An omissions.json row code records after the model ruled keeps the model's ruling (advisor's ruling on the
second-read count, 2026-11-28): 01e's S007@4687-4768 was ruled not_material (da2da8e35802b56e) and recorded
OVER_DECLARATIONS_BUDGET with "ruling": null, so a collector reading the recorded outcome lost the judgement.
Offline: no model call."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
W = ROOT / "backend" / "scripts" / "whatholdsup"
sys.path.insert(0, str(W))

import omission_rulings_backfill as BF  # noqa: E402
import omissions as O  # noqa: E402
import ruling as R  # noqa: E402

CASE_01E = ROOT / "issues" / "WHU-OT1-01e-whu-lean-orch-t1-q1-01e"


def _finding():
    return {"key": "S007@4687-4768", "source": "S007", "at": [4687, 4768], "held_sha256": "h", "quote_sha256": "q",
            "origins": ["S007-37"], "held_quote": "a held quotation"}


def test_lean_no_place_keeps_the_ruling_id_and_verdict(tmp_path, monkeypatch):
    monkeypatch.setattr(O, "load", lambda case, raw=False: {"omissions": []} if not (case / O.RECORD).exists()
                        else json.loads((case / O.RECORD).read_text()))
    e = R.lean_no_place(tmp_path, _finding(), {}, "over the declarations budget (10)", O.OVER_DECLARATIONS,
                        ruling="da2da8e35802b56e", model_verdict="not_material")
    row = json.loads((tmp_path / O.RECORD).read_text())["omissions"][0]
    assert e["outcome"] == O.OVER_DECLARATIONS
    assert row["outcome"] == O.OVER_DECLARATIONS and row["ruling"] == "da2da8e35802b56e"
    assert row["model_verdict"] == "not_material"


def test_a_row_with_no_model_verdict_has_no_field(tmp_path):
    O.record(tmp_path, _finding(), outcome=O.OVER_DECLARATIONS, reason="r", by="code")
    row = json.loads((tmp_path / O.RECORD).read_text())["omissions"][0]
    assert row["ruling"] is None and "model_verdict" not in row


def test_every_budget_path_after_a_ruling_passes_it_on():
    src = (W / "ruling.py").read_text(encoding="utf-8")
    assert src.count('O.declaration_budget(n_body)), rid, "out_of_scope")') == 2
    assert src.count('O.declaration_budget(n_body)), rid, "not_material")') == 1
    assert "ruling=ruling, model_verdict=verdict" in src


def test_the_backfill_reads_the_latest_ruling_at_or_before_the_row(tmp_path):
    (tmp_path / "rulings").mkdir()
    rows = [{"ruling_kind": "omission", "source": "S007", "offsets": [4687, 4768], "id": "old", "ruling": "out_of_scope",
             "at": "2026-11-27T13:00:00+00:00"},
            {"ruling_kind": "omission", "source": "S007", "offsets": [4687, 4768], "id": "da2da8e35802b56e",
             "ruling": "not_material", "at": "2026-11-27T13:33:19+00:00"},
            {"ruling_kind": "omission", "source": "S007", "offsets": [4687, 4768], "id": "later", "ruling": "x",
             "at": "2026-11-27T14:00:00+00:00"}]
    (tmp_path / "rulings" / "rulings.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (tmp_path / "omissions.json").write_text(json.dumps({"omissions": [
        {"key": "S007@4687-4768", "source": "S007", "at": [4687, 4768], "outcome": BF.OVER, "ruling": None,
         "decided_at": "2026-11-27T13:33:19+00:00"}]}))
    sets, missing = BF.plan(tmp_path)
    assert sets == [("S007@4687-4768", "da2da8e35802b56e", "not_material")] and missing == []
    BF.apply(tmp_path, sets)
    row = json.loads((tmp_path / "omissions.json").read_text())["omissions"][0]
    assert row["ruling"] == "da2da8e35802b56e" and row["model_verdict"] == "not_material"


def test_01e_s007_keeps_its_ruling_on_record():
    doc = json.loads((CASE_01E / "omissions.json").read_text(encoding="utf-8"))
    row = next(e for e in doc["omissions"] if e["key"] == "S007@4687-4768")
    assert row["outcome"] == "OVER_DECLARATIONS_BUDGET"
    assert row["ruling"] == "da2da8e35802b56e" and row["model_verdict"] == "not_material"
    others = {e["key"]: e.get("model_verdict") for e in doc["omissions"] if e["outcome"] == "OVER_DECLARATIONS_BUDGET"}
    assert others == {"S005@7315-7514": "out_of_scope", "S007@4687-4768": "not_material",
                      "S007@5641-5929": "out_of_scope", "S007@33035-33147": "out_of_scope"}


def test_no_case_has_an_over_budget_row_left_without_its_ruling():
    out = {}
    for case in sorted((ROOT / "issues").glob("WHU-*")):
        sets, _missing = BF.plan(case)
        if sets:
            out[case.name] = sets
    assert out == {}
