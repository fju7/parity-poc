#!/usr/bin/env python3
"""Build one case copy per kept item (planted_errors_design.md §2.1). $0, code only.

    python3 planted/copies.py build      every item in kept_items.jsonl -> issues/WHU-SD-NNN-whu-validity-sd-NNN/
    python3 planted/copies.py remove     archive every copy to the private folder and delete it from issues/

A copy is its base case folder copied whole (git-ignored: issues/WHU-SD-*/), with:
  * issue.json: id WHU-SD-NNN, slug whu-validity-sd-NNN (the seeded-defect line's ledger prefix), "study": true (so
    publish refuses it), run_cap_usd COPY_CAP; nothing in it names the item, its type or its label;
  * the library record of the base copied under the copy's slug (the same documents; nothing added or changed);
  * the page edited by the item's edits, word for word (an edit that cannot be placed word for word drops the item,
    counted as "unplaceable");
  * the bindings: a sentence that replaces one bound sentence keeps that binding's span ("binding unchanged", as the
    frozen §9); every other new sentence is bound by code to the top BM25 passage of the source it cites; a deleted
    sentence's binding is removed;
  * a fake citation's source-list entry added to the page's source list (never to sources.json: no registry has it).
The map copy -> item is private (copies.json); the case folder never says what was planted.
"""
from __future__ import annotations

import html as H
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
W = ROOT / "backend" / "scripts" / "whatholdsup"
sys.path.insert(0, str(W))
PRIVATE = Path.home() / "Projects" / "whu-study-private" / "planted"
LIB = ROOT / "backend" / "data" / "whatholdsup" / "library" / "issues"
COPY_CAP = 6.0


def case_of(slug: str) -> Path:
    return next((ROOT / "issues").glob("WHU-*-%s" % slug))


def place(html: str, old: str, new: str) -> str | None:
    for o, n in ((old, new), (H.escape(old, quote=False), H.escape(new, quote=False))):
        if html.count(o) == 1:
            if n == "":
                i = html.index(o)
                j = i + len(o)
                if j < len(html) and html[j] == " ":
                    j += 1
                elif i > 0 and html[i - 1] == " ":
                    i -= 1
                return html[:i] + html[j:]
            return html.replace(o, n)
    return None


def place_all(html: str, edits: list[dict]) -> str | None:
    """Every edit located in the ORIGINAL page first (each old sentence exactly once, as written or HTML-escaped),
    then applied from the end, so a new text that repeats another edited sentence (a moved sentence) cannot make
    a later edit ambiguous. None if any edit cannot be placed or two edits overlap."""
    spots = []
    for e in edits:
        hit = None
        for o, n in ((e["old"], e["new"]), (H.escape(e["old"], quote=False), H.escape(e["new"], quote=False))):
            if html.count(o) == 1:
                hit = (html.index(o), html.index(o) + len(o), n)
                break
        if hit is None:
            return None
        spots.append(hit)
    spots.sort()
    if any(a[1] > b[0] for a, b in zip(spots, spots[1:])):
        return None
    for i, j, n in reversed(spots):
        if n == "":
            if j < len(html) and html[j] == " ":
                j += 1
            elif i > 0 and html[i - 1] == " ":
                i -= 1
        html = html[:i] + n + html[j:]
    return html


def cite_source(sentence: str, srcs: list[dict]) -> str | None:
    nums = re.findall(r"\[(\d+)(?:,\s*\d+)*\]", sentence)
    by = {n: s.get("id") for n, s in enumerate(srcs, 1)}
    return by.get(int(nums[-1])) if nums else None


def build_one(n: int, it: dict) -> dict:
    import bindings as B
    import passage_index as P
    base = case_of(it["base"])
    slug = "whu-validity-sd-%03d" % n
    dest = ROOT / "issues" / ("WHU-SD-%03d-%s" % (n, slug))
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(base, dest)
    for p in sorted((dest / "draft").glob(it["base"] + ".html*")):
        p.rename(p.with_name(p.name.replace(it["base"], slug, 1)))
    issue = json.loads((dest / "issue.json").read_text(encoding="utf-8"))
    issue.update({"id": "WHU-SD-%03d" % n, "slug": slug, "study": True, "run_cap_usd": COPY_CAP,
                  "_round_note": "A copy for the planted-errors test (planted_errors_design.md); never published."})
    (dest / "issue.json").write_text(json.dumps(issue, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    rec = json.loads((LIB / ("%s.json" % it["base"])).read_text(encoding="utf-8"))
    rec["issue"] = slug
    (LIB / ("%s.json" % slug)).write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    page = dest / "draft" / ("%s.html" % slug)
    html = page.read_text(encoding="utf-8")
    got = place_all(html, it["edits"])
    if got is None:
        shutil.rmtree(dest)
        (LIB / ("%s.json" % slug)).unlink()
        return {"item_id": it["item_id"], "copy": None, "why": "unplaceable"}
    html = got
    if it.get("fake_source"):
        f = it["fake_source"]
        entry = '<div class="src"><span class="tag">[%d]</span> %s. doi:%s</div>' % (f["number"], H.escape(f["title"]),
                                                                                     f["doi"])
        last = html.rfind('<div class="src">')
        end = html.index("</div>", last) + len("</div>")
        html = html[:end] + "\n" + entry + html[end:]
    page.write_text(html, encoding="utf-8")
    bp = dest / "bindings.json"
    doc = json.loads(bp.read_text(encoding="utf-8"))
    rows = doc.get("bindings") or {}
    srcs = json.loads((dest / "sources.json").read_text(encoding="utf-8")).get("sources") or []
    import ruling as R
    held = R.held_texts(slug)
    one_for_one = len(it["edits"]) == 1 and it["edits"][0]["new"] and it["type"] != "purpose_miss"
    for e in it["edits"]:
        old_fp = B.fingerprint(e["old"])
        old_row = rows.pop(old_fp, None)
        if not e["new"]:
            continue
        import source_ledger as L
        news = [" ".join(s.split()) for s in L.sentences(e["new"]) if s.strip()]
        for s in news:
            fp = B.fingerprint(s)
            if one_for_one and old_row and len(news) == 1:
                row = dict(old_row, sentence=s, sentence_sha=fp)
            else:
                sid = cite_source(s, srcs)
                if not sid or sid not in held:
                    row = dict(B.blank_row(s, "planted sentence with no held citation"), on_page=True)
                else:
                    got = P.retrieve(held[sid], s, k=1)["retrieved"]
                    a, b = (got[0][0], got[0][1]) if got else (0, min(600, len(held[sid])))
                    row = dict(B.blank_row(s, "planted sentence (bound by code to its cited source's top passage)"),
                               on_page=True, source_id=sid, span=held[sid][a:b], offsets=[a, b], locator_type="prose",
                               locator="passage %s@%d" % (sid, a))
            rows[fp] = row
    doc["bindings"] = rows
    bp.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return {"item_id": it["item_id"], "copy": slug, "case": dest.name, "base": it["base"]}


def build() -> int:
    items = [json.loads(l) for l in (PRIVATE / "kept_items.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    import random
    order = list(items)
    random.Random("%d/planted/copy-order" % int("73770f2", 16)).shuffle(order)   # copy numbers say nothing of type
    out = [build_one(n, it) for n, it in enumerate(order, 1)]
    (PRIVATE / "copies.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({"copies": sum(1 for x in out if x["copy"]), "unplaceable": [x for x in out if not x["copy"]]},
                     indent=1))
    return 0


def remove() -> int:
    arch = PRIVATE / "copies_archive"
    arch.mkdir(exist_ok=True)
    for d in sorted((ROOT / "issues").glob("WHU-SD-*")):
        shutil.copytree(d, arch / d.name, dirs_exist_ok=True)
        slug = json.loads((d / "issue.json").read_text(encoding="utf-8"))["slug"]
        shutil.rmtree(d)
        lp = LIB / ("%s.json" % slug)
        if lp.exists():
            lp.unlink()
    return 0


if __name__ == "__main__":
    sys.exit({"build": build, "remove": remove}[sys.argv[1]]())
