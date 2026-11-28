#!/usr/bin/env python3
"""Omissions: what code decides about a finding the page left out.

Post-study fix 2, step 3 (2026-10-27). docs/whu-fix2-omission-rulings-design.md,
sections 2 and 2.4.

An omission objection (source_advocate type LEAVES_OUT) or an unaccounted
headline conclusion (coverage_check.py) goes to the omission ruling. Before any
model is asked, code decides three things here, and the model never decides
them:

  1. IS THE FINDING IN THE HELD SOURCE. The quotation is located in the held
     text (audit_stage.locate, the comparison every quotation check uses). Not
     found is NOT_IN_SOURCE, decided here, and no model is called. Found, its
     offsets and the held text's sha256 are recorded, and every later step
     quotes from the offsets, never from the advocate's words.
  2. ONE FINDING, ONE RULING. Findings from the same source whose offsets
     overlap are merged before ruling.
  3. A SCOPE ELEMENT IS REAL. An OUT_OF_SCOPE outcome must name words of the
     issue.json question or one of the premise's scope.out entries
     (premise.scope_of). An element that is in neither is refused, and the
     finding goes to a person.

THE RECORDS
-----------
issues/<case>/omissions.json (committed): one entry per decided finding --
source id, held-text sha256, offsets, the quotation's sha256, outcome, the
scope element, the reason in WHU's own words, who decided, the ruling id. NO
SOURCE TEXT: the repository is public and source quotations are never
committed (RUN.md ruling 3). The quoted text goes to rulings/omissions.jsonl,
which is ignored and archived privately. A reason that quotes the source is
stored with the quotation replaced by its location (redact; 2026-10-28), and
written whole to the private record.

THE BUDGETS
-----------
At most min(8, 15% of body sentences) ADD sentences, and at most min(10, 20% of
body sentences) declarations shown to readers (OUT_OF_SCOPE and NOT_MATERIAL,
fix 2 ruling 3 of 27 October 2026). Anything past a budget goes to a person,
never off the record.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

ADD, OUT_OF_SCOPE, NOT_MATERIAL, NOT_IN_SOURCE = "ADD", "OUT_OF_SCOPE", "NOT_MATERIAL", "NOT_IN_SOURCE"
# NOT ADDED BECAUSE A BUDGET WAS FULL (post-study, mid-rerun tool fix,
# 2026-10-28). Its reason must name WHICH cap -- "additions" or "declarations"
# (cap_of) -- and the readers' list says so: "Not added: ... the page's limit for
# additions was reached".
NOT_ADDED_CAP = "NOT_ADDED_CAP"
# Lean WHU only (process doc §4.6.1, the ruling paths; advisor, 2026-11-05): an ADD
# with no place on the page, recorded by code and listed for readers as "Not added".
NOT_ADDED_NO_PLACE = "NOT_ADDED_NO_PLACE"
# Lean rule 3a (process doc §4.6.1; advisor, 5 November 2026): an ADD code refuses
# because its span is not in the finding becomes code's own "Not added" line.
NOT_ADDED_BEYOND = "NOT_ADDED_BEYOND"
# Lean WHU (process doc §4.6.1, "Correction after Q1-04b"; advisor, 6 November 2026): an
# ADD past the additions budget becomes code's own "Not added" line; no person is asked.
NOT_ADDED_OVER_BUDGET = "NOT_ADDED_OVER_BUDGET"
# Advisor, 2026-11-23 (after attempt 15): a sentence that could not be written as one sentence (twice) becomes
# code's own "Not added" line; for a relevant held judgement this is its declaration, never a drop.
NOT_ADDED_NOT_ONE = "NOT_ADDED_NOT_ONE_SENTENCE"
# Advisor's ruling 1 on P152 (2026-11-26): an ADD inserted after a sentence a later step removed is removed with it
# (orch/apply.py, the anchor cascade) and becomes code's own "Not added" line -- found in our sources, not stated on
# this page. Recorded in orchestrator/applied.jsonl (cascade_of), never written into omissions.json by the step that
# removed the anchor; load() overlays it.
NOT_ADDED_ANCHOR = "NOT_ADDED_ANCHOR_REMOVED"
CODE_NOT_ADDED = (NOT_ADDED_NO_PLACE, NOT_ADDED_BEYOND, NOT_ADDED_OVER_BUDGET, NOT_ADDED_NOT_ONE, NOT_ADDED_ANCHOR)
# Lean WHU, advisor's ruling 4 on P171-P176 (2026-11-27): the omission paths that went to a person end in code.
#   DECLARED_UNRULED   the ruling reply was not usable: the finding goes onto the readers' list as declared
#                      ("Not added: ... (our ruling on it could not be completed)"), counted against the budget.
#   OVER_DECLARATIONS  a declaration past the declarations budget: the page is Not Ready (an honest stop).
#   WITHDRAWN          NOT_MATERIAL on a SERIOUS objection that CHANGES the conclusion is not accepted from the
#                      machine: the conclusion sentence it is about is withdrawn (the lean fail-safe removes it).
#   REFUSED_LICENCE    an objection on a source whose licence forbids machine reading: refused and recorded.
# (A refused OUT_OF_SCOPE element is recorded OUT_OF_SCOPE with no element: it counts against the budget.)
DECLARED_UNRULED = "DECLARED_UNRULED"
OVER_DECLARATIONS = "OVER_DECLARATIONS_BUDGET"
WITHDRAWN = "CONCLUSION_WITHDRAWN"
REFUSED_LICENCE = "REFUSED_LICENCE"
LEAN_SETTLED = CODE_NOT_ADDED + (DECLARED_UNRULED, OVER_DECLARATIONS, WITHDRAWN, REFUSED_LICENCE)
OUTCOMES = (ADD, OUT_OF_SCOPE, NOT_MATERIAL, NOT_IN_SOURCE, NOT_ADDED_CAP, NOT_ADDED_NO_PLACE, NOT_ADDED_BEYOND,
            NOT_ADDED_OVER_BUDGET, NOT_ADDED_NOT_ONE, NOT_ADDED_ANCHOR, DECLARED_UNRULED, OVER_DECLARATIONS,
            WITHDRAWN, REFUSED_LICENCE)
APPLIED_LOG = "orchestrator/applied.jsonl"
CAPS = ("additions", "declarations")
TO_PERSON = "TO_PERSON"
RECORD = "omissions.json"
PRIVATE = "omissions.jsonl"          # under rulings/, never committed
_CAP_WORD = re.compile(r"\b(additions|declarations)\b", re.I)


def cap_of(reason: str) -> str | None:
    """'additions' or 'declarations' when REASON names exactly one of the two
    caps; None when it names neither or both."""
    named = {m.group(1).lower() for m in _CAP_WORD.finditer(reason or "")}
    return named.pop() if len(named) == 1 else None


ADD_CAP, ADD_SHARE = 8, 0.15
DECLARE_CAP, DECLARE_SHARE = 10, 0.20
MIN_ELEMENT_WORDS = 2


def sha(s: str) -> str:
    return hashlib.sha256((s or "").encode("utf-8")).hexdigest()


def _A():
    import audit_stage as A
    return A


# ---------------------------------------------------------------- 1. in the held source

def locate(quote: str, held_text: str) -> tuple[int, int] | None:
    """(start, end) of QUOTE in HELD_TEXT, by audit_stage.locate; None if absent."""
    if not (quote or "").strip() or not held_text:
        return None
    return _A().locate(quote, held_text)


def precheck(finding: dict, held: dict[str, str]) -> dict:
    """Code's decision on one finding {source, quote, ...}: either an outcome
    NOT_IN_SOURCE, or the finding with its verified offsets ("at") added.
    HELD maps a bare source id to its held text (ruling.held_texts)."""
    text = held.get(finding.get("source") or "") or ""
    if not text:
        return dict(finding, outcome=NOT_IN_SOURCE, why="no held text for %s" % finding.get("source"))
    at = locate(finding.get("quote") or "", text)
    if at is None:
        return dict(finding, outcome=NOT_IN_SOURCE,
                    why="the quotation is not in the held text of %s" % finding.get("source"))
    return dict(finding, at=list(at), held_sha256=sha(text), quote_sha256=sha(text[at[0]:at[1]]),
                held_quote=text[at[0]:at[1]])


# ---------------------------------------------------------------- 2. one finding, one ruling

def merge(findings: list[dict]) -> list[dict]:
    """Located findings from the same source whose offsets overlap become one,
    carrying every origin it merges ("origins") and the widest offsets."""
    out: list[dict] = []
    for f in sorted([f for f in findings if f.get("at")], key=lambda f: (f["source"], f["at"][0])):
        last = out[-1] if out else None
        if last and last["source"] == f["source"] and f["at"][0] < last["at"][1]:
            last["origins"].extend(f.get("origins") or [f.get("origin")])
            last["at"] = [last["at"][0], max(last["at"][1], f["at"][1])]
            continue
        out.append(dict(f, origins=list(f.get("origins") or [f.get("origin")])))
    return out + [f for f in findings if not f.get("at")]


def fill_quotes(findings: list[dict], held: dict[str, str]) -> list[dict]:
    """After merge(): the held quotation and its sha256 from the final offsets."""
    for f in findings:
        if f.get("at"):
            t = held[f["source"]]
            f["held_quote"] = t[f["at"][0]:f["at"][1]]
            f["quote_sha256"] = sha(f["held_quote"])
    return findings


# ---------------------------------------------------------------- 3. a scope element is real

def _fold(s: str) -> str:
    s = unicodedata.normalize("NFKC", s or "").lower()
    s = re.sub(r"[‘’“”\"'.,;:()–—-]", " ", s)
    return " ".join(s.split())


def scope_element_ok(element: str, scope: dict) -> tuple[bool, str]:
    """Is ELEMENT words of the question or of a scope.out entry? SCOPE is
    premise.scope_of(slug). At least MIN_ELEMENT_WORDS words, matched with case,
    punctuation and spacing folded; an ellipsis splits it into parts that must
    each match, in order, in the same place."""
    parts = [p for p in (_fold(x) for x in re.split(r"…|\.\.\.", element or "")) if p]
    if sum(len(p.split()) for p in parts) < MIN_ELEMENT_WORDS:
        return False, "the scope element names fewer than %d words" % MIN_ELEMENT_WORDS
    places = [("the question", scope.get("question") or "")] + \
             [("scope.out: %s" % o.get("what"), "%s %s" % (o.get("what") or "", o.get("why") or ""))
              for o in scope.get("out") or []]
    for name, text in places:
        hay, i = _fold(text), 0
        for p in parts:
            j = hay.find(p, i)
            if j < 0:
                break
            i = j + len(p)
        else:
            return True, "in %s" % name
    return False, "%r is in neither the question nor a scope.out entry" % (element or "")


# ---------------------------------------------------------------- the budgets

def add_budget(n_body: int) -> int:
    return min(ADD_CAP, int(ADD_SHARE * n_body))


def declaration_budget(n_body: int) -> int:
    return min(DECLARE_CAP, int(DECLARE_SHARE * n_body))


# ---------------------------------------------------------------- the records

def record_path(case: Path) -> Path:
    return case / RECORD


def private_path(case: Path) -> Path:
    return case / "rulings" / PRIVATE


def cascaded(case: Path) -> dict:
    """{omission key: the cascade record} from the orchestrator's applied log (orch/apply.py)."""
    p = Path(case) / APPLIED_LOG
    out = {}
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get("cascade_of") and r.get("omission_key"):
                    out[r["omission_key"]] = r
    return out


def load(case: Path, raw: bool = False) -> dict:
    """omissions.json; unless RAW, with every ADD the anchor cascade removed read as NOT_ADDED_ANCHOR_REMOVED."""
    p = record_path(case)
    doc = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"omissions": []}
    if raw:
        return doc
    gone = cascaded(case)
    if gone:
        doc["omissions"] = [dict(e, outcome=NOT_ADDED_ANCHOR, cascade=gone[e["key"]].get("key"))
                            if e.get("key") in gone and e.get("outcome") == ADD else e
                            for e in doc.get("omissions") or []]
    return doc


PUBLIC_FIELDS = ("key", "source", "held_sha256", "at", "quote_sha256", "outcome", "element", "reason",
                 "reason_for_reader", "by", "ruling", "origins", "on_page", "after", "decided_at")


def entry_key(f: dict) -> str:
    return "%s@%s-%s" % (f.get("source"), (f.get("at") or ["", ""])[0], (f.get("at") or ["", ""])[1])


# A REASON THAT QUOTES THE SOURCE (post-study, mid-rerun tool fix, 2026-10-28).
# The ruling model's reason is WHU's record of why, and on WHU-S01r/S07r it
# quoted the finding back -- so omissions.json carried source text and the leak
# guard blocked. The public reason now carries the quotation's LOCATION
# ("[S003@1204-1311]", offsets in the held text) in place of every run of
# REDACT_WORDS or more words of the held text; the reason as the model wrote it
# goes to the private record with the quotation.
REDACT_WORDS = 6                 # the leak guard's run length
_EDGE = "‘’“”\"'.,;:()–—-"          # what _fold drops at a word's edges


def _words(text: str) -> list[tuple[str, int, int]]:
    """(folded word, start, end) for every word of TEXT; a raw token that folds
    to several words gives each the token's span."""
    out = []
    for m in re.finditer(r"\S+", text or ""):
        tok = m.group()
        lead = len(tok) - len(tok.lstrip(_EDGE))           # quote marks stay outside the span
        tail = len(tok) - len(tok.rstrip(_EDGE))
        for w in _fold(tok).split():
            out.append((w, m.start() + lead, m.end() - tail))
    return out


def redact(reason: str, source: str, held_text: str, min_words: int = REDACT_WORDS) -> str:
    """REASON with every run of MIN_WORDS+ consecutive held-text words replaced by
    "[SOURCE@start-end]", the run's offsets in HELD_TEXT."""
    if not reason or not held_text:
        return reason
    rw, hw = _words(reason), _words(held_text)
    hwords = [w for w, _s, _e in hw]
    first = {}
    for j in range(len(hwords) - min_words + 1):
        first.setdefault(tuple(hwords[j:j + min_words]), []).append(j)
    cuts, i = [], 0
    while i <= len(rw) - min_words:
        starts = first.get(tuple(w for w, _s, _e in rw[i:i + min_words]))
        if not starts:
            i += 1
            continue
        best_j, best_n = starts[0], min_words
        for j in starts:
            n = min_words
            while i + n < len(rw) and j + n < len(hw) and rw[i + n][0] == hwords[j + n]:
                n += 1
            if n > best_n:
                best_j, best_n = j, n
        cuts.append((rw[i][1], rw[i + best_n - 1][2], hw[best_j][1], hw[best_j + best_n - 1][2]))
        i += best_n
    for r0, r1, h0, h1 in reversed(cuts):
        reason = reason[:r0] + "[%s@%d-%d]" % (source, h0, h1) + reason[r1:]
    return reason


def record(case: Path, f: dict, *, outcome: str, reason: str, by: str, element: str = "",
           ruling: str | None = None, on_page: str | None = None, after: str | None = None,
           held_text: str | None = None, reason_for_reader: str = "", model_verdict: str | None = None) -> dict:
    """Write one decision: the public entry (no source text) to omissions.json,
    the quotation itself to rulings/omissions.jsonl. Returns the public entry.
    With HELD_TEXT (the finding's source's text, or {sid: text} for every held
    text -- fix 2), the public reason has any quoted source text replaced by its
    location (redact)."""
    if outcome not in OUTCOMES + (TO_PERSON,):
        raise ValueError("outcome must be one of %s" % ", ".join(OUTCOMES + (TO_PERSON,)))
    if outcome == NOT_ADDED_CAP and not cap_of(reason):
        raise ValueError("NOT_ADDED_CAP needs a reason naming which cap: %s" % " or ".join(CAPS))
    # Fix 2 (process doc §4.6.1; advisor, 5 November 2026): HELD_TEXT may be every
    # held text {sid: text}; the public reason is then redacted against each, the
    # finding's own source first, as leaks_source_text checks them all.
    def _public(t: str) -> str:
        if not held_text or not t:
            return t
        if isinstance(held_text, dict):
            own = f.get("source")
            for sid in [own] + sorted(k for k in held_text if k != own):
                if held_text.get(sid):
                    t = redact(t, sid, held_text[sid])
            return t
        return redact(t, f.get("source"), held_text)
    public_reason = _public(reason)
    e = {"key": entry_key(f), "source": f.get("source"), "held_sha256": f.get("held_sha256"),
         "at": f.get("at"), "quote_sha256": f.get("quote_sha256"), "outcome": outcome,
         "element": element, "reason": public_reason, "by": by, "ruling": ruling,
         **({"reason_for_reader": _public(reason_for_reader)} if (reason_for_reader or "").strip() else {}),
         **({"model_verdict": model_verdict} if model_verdict else {}),
         "origins": f.get("origins") or [f.get("origin")], "on_page": on_page, "after": after,
         "decided_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    doc = load(case, raw=True)
    doc["omissions"] = [x for x in doc.get("omissions") or [] if x.get("key") != e["key"]] + [e]
    record_path(case).write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    pp = private_path(case)
    pp.parent.mkdir(parents=True, exist_ok=True)
    with open(pp, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"key": e["key"], "quote": f.get("held_quote") or f.get("quote"),
                             "outcome": outcome, "at": e["decided_at"],
                             "reason": reason}, ensure_ascii=False) + "\n")
    return e


# ---------------------------------------------------------------- the preflight (fix 2, step 9)

ROW = "omission objections ruled"
ADOPTED = "2026-10-27T20:00:00+00:00"
PUBLISHED_ACTIONS = ("publish", "republish")


def published_before_adoption(slug: str, record_rows: list[dict]) -> str:
    first = [r for r in record_rows if r.get("issue") == slug and r.get("action") in PUBLISHED_ACTIONS]
    return first[0]["at"] if first and first[0]["at"] < ADOPTED else ""


def skipped(slug: str, record_rows: list[dict] | None, label: str) -> list[tuple[str, str, str]]:
    first = published_before_adoption(slug, record_rows or [])
    return [(label, "ok", "SKIPPED — first published %s, before fix 2 was adopted (%s)"
             % (first[:10], ADOPTED[:10]))] if first else []


def preflight_rows(slug: str, record_rows: list[dict] | None = None, *, case: Path | None = None,
                   held: dict[str, str] | None = None) -> list[tuple[str, str, str]]:
    """BLOCKED while any LEAVES_OUT advocate objection is open (not yet ruled by
    ruling.py omissions, or sent to a person who has not closed it), or while
    omissions.json holds any run of source text."""
    s = skipped(slug, record_rows, ROW)
    if s:
        return s
    import ruling as R
    import source_store as store
    case = case or store.case_dir(slug)
    held = held if held is not None else R.held_texts(slug)
    done = load(case).get("omissions") or []
    # Lean WHU: an item whose omission code recorded as "Not added" (no place, or
    # beyond the finding) is listed for readers and reported in the advocate's
    # INFO row, not closed -- and not open here either (advisor's ruling after
    # Q1-01b; by item id).
    import lean
    code = ({h for e in done if e.get("outcome") in LEAN_SETTLED for h in e.get("origins") or []}
            if lean.enabled() else set())
    open_ = [it["head"] for it in R._leaves_out(slug, case) if it["head"] not in code]
    leaks = leaks_source_text(case, held)
    over = [e for e in done if e.get("outcome") == OVER_DECLARATIONS] if lean.enabled() else []
    counts = {}
    for e in done:
        counts[e.get("outcome")] = counts.get(e.get("outcome"), 0) + 1
    if open_ or leaks or over:
        bits = []
        if over:
            bits.append("Not Ready: %d finding(s) past the declarations budget (an honest stop; ruling 4 on "
                        "P171-P176): %s" % (len(over), ", ".join(e.get("key") or "?" for e in over[:3])))
        if open_:
            bits.append("%d LEAVES_OUT objection(s) open (e.g. %s): run ruling.py omissions %s, or a person "
                        "closes each with OMISSION/DID" % (len(open_), ", ".join(open_[:3]), slug))
        if leaks:
            bits.append("omissions.json holds source text (%s); it must hold offsets and hashes only"
                        % leaks[0][:80])
        return [(ROW, "BLOCKED", "; ".join(bits))]
    return [(ROW, "ok", "%d omission decision(s): %s" % (
        len(done), ", ".join("%d %s" % (n, k) for k, n in sorted(counts.items())) or "none needed"))]


def _record_strings(obj) -> list[str]:
    """Every string (keys and values) in a parsed JSON record, in order."""
    if isinstance(obj, str):
        return [obj]
    if isinstance(obj, dict):
        out = []
        for k, v in obj.items():
            out += _record_strings(k) + _record_strings(v)
        return out
    if isinstance(obj, list):
        out = []
        for v in obj:
            out += _record_strings(v)
        return out
    return []


def leaks_source_text(case: Path, held: dict[str, str], min_words: int = REDACT_WORDS) -> list[str]:
    """Every run of MIN_WORDS consecutive whole words of any held text that
    appears, as the same whole words in a row, in omissions.json: the committed
    record must hold none (a test helper and a preflight guard).

    Whole words, tokenised and normalised as `redact` does (`_words`; advisor's
    ruling of 6 November 2026 after Q1-02b): a raw substring test had matched a
    run ending "an" inside "and". The record's text is every string it holds
    (so JSON escapes and line breaks inside a string do not hide a run); a file
    that does not parse is read as raw text."""
    p = record_path(case)
    if not p.exists():
        return []
    raw = p.read_text(encoding="utf-8")
    try:
        strings = _record_strings(json.loads(raw))
    except ValueError:
        strings = [raw]
    runs = set()
    for s in strings:
        w = [x for x, _a, _b in _words(s)]
        for i in range(0, len(w) - min_words + 1):
            runs.add(tuple(w[i:i + min_words]))
    out = []
    for sid, text in held.items():
        w = [x for x, _a, _b in _words(text)]
        for i in range(0, len(w) - min_words + 1):
            run = tuple(w[i:i + min_words])
            if run in runs:
                out.append("%s: %r" % (sid, " ".join(run)))
                break
    return out
