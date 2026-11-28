#!/usr/bin/env python3
"""The planted-errors test's runner (planted_errors_design.md §3, §6; advisor's rulings on P235).

    python3 planted/run.py plan        the subsets and the reviewer inputs, privately; $0
    python3 planted/run.py run         every remaining step, in order, under the caps; resumable
    python3 planted/run.py status      what is done, spent and left

REFUSES to make any paid call unless freeze.verify() passes: every frozen file's sha256 equals FREEZE.json's.
Spend: every call is on a ledger issue starting whu-validity-sd- (the $89 line, spend_ledger.check_line_cap) and
under the run cap RUN_CAP (the approved needed cap), checked before every step as run spend + the step's cap
(highest same-config measured x 2, standing rule 2); the day cap (spend_ledger.check_day_cap) and the room rule
(today's ledger + the step's likely cost <= ROOM: $50 a day to 2026-11-30, $15 from 2026-12-01). A step that does
not fit today stops the run cleanly ("room: run again tomorrow"); `run` resumes where it stopped.
Steps, in order: the baseline overstatement of each base page (its pairs then carried into every copy), then per
copy: code rows (publish.py check, $0), the lean audit (incremental), the overstatement check, the changecheck, the
gate (its subset), the advocate and omission rulings (their subset), then the reviewers: Claude on every copy,
Google on its subset, OpenAI on its subset (inside Google's), Claude with reasoning off on its subset.
Records: ~/Projects/whu-study-private/planted/run/<copy>/<step>.json (+ raw replies); never the repo.
"""
from __future__ import annotations

import json
import os
import random
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
W = ROOT / "backend" / "scripts" / "whatholdsup"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(W))
sys.path.insert(0, str(HERE.parents[1] / "scripts"))           # judge_m1.py
PRIVATE = Path.home() / "Projects" / "whu-study-private" / "planted"
RUN = PRIVATE / "run"
PY = str(ROOT / "backend" / "venv" / "bin" / "python3")
RUN_CAP = 88.87                # the needed cap on the line basis (ruling 3 after the outside review)
SEED = int("73770f2", 16)
CLAUDE = "claude-opus-5-5"
MAX_OUT = 8000
# per-step (likely, cap) in dollars: measured means and highest same-config x 2 (planted_errors_estimate.py)
STEP_COST = {"audit": (0.046, 0.46), "overstatement": (0.009, 0.10), "changecheck": (0.034, 0.068),
             "gate": (0.72, 1.70), "advocate": (1.28, 17.20), "omissions": (0.58, 1.58),
             "review_claude": (0.21, 0.64), "review_google": (0.19, 0.56), "review_openai": (0.20, 1.40),
             "review_claude_off": (0.15, 0.64), "baseline_overstatement": (0.45, 1.20),
             "second_read": (1.25, 3.15)}
ADVOCATE_COPY_CAP = 18.0     # covers source_advocate's own stage estimate (up to $17.19 on WHU-L1-04c's 4 sources)
GATE_TYPES = ("wrong_figure", "fake_citation", "misstated_direction")
ADVOCATE_TYPES = ("omitted_headline", "conflicting_sources", "scope_shift")


def S():
    import importlib.util
    sp = importlib.util.spec_from_file_location("spend_ledger", ROOT / "backend/scripts/spend_ledger.py")
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def room() -> float:
    return 50.0 if datetime.now(timezone.utc) < datetime(2026, 12, 1, tzinfo=timezone.utc) else 15.0


def today_spent(sl) -> float:
    d = datetime.now(timezone.utc).date().isoformat()
    return sum(float(e.get("usd") or 0) for e in sl.entries() if str(e.get("at", "")).startswith(d))


def run_spent(sl) -> float:
    return sum(float(e.get("usd") or 0) for e in sl.entries()                # the whole line, every call counted
               if str(e.get("issue") or "").startswith("whu-validity-sd-"))


class Room(RuntimeError):
    pass


def fits(step: str) -> None:
    """Raise Room if STEP does not fit today, or SystemExit if it does not fit the run cap / line."""
    sl = S()
    likely, cap = STEP_COST[step]
    if run_spent(sl) + cap > RUN_CAP:
        raise SystemExit("run cap: $%.2f spent + the next step's cap $%.2f > $%.2f" % (run_spent(sl), cap, RUN_CAP))
    sl.check_line_cap("whu-validity-sd-run", cap)
    if today_spent(sl) + likely > room():
        raise Room("room: today's ledger $%.2f + $%.2f likely > $%.2f; run again tomorrow"
                   % (today_spent(sl), likely, room()))
    sl.check_day_cap(cap)


# ---------------------------------------------------------------- the plan ($0)

def items() -> dict:
    its = {json.loads(l)["item_id"]: json.loads(l) for l in
           (PRIVATE / "kept_items.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
    copies = json.loads((PRIVATE / "copies.json").read_text(encoding="utf-8"))
    return {c["copy"]: dict(its[c["item_id"]], copy=c["copy"]) for c in copies if c.get("copy")}


def subsets(by: dict) -> dict:
    """Nested, stratified by type, from the frozen seed: google 64 (openai 32 inside it), claude-off 48 (24 wrong,
    24 correct), the gate's 16 (4 each of GATE_TYPES + 4 correct), the advocate's 8 (2 each of ADVOCATE_TYPES + 2
    correct)."""
    rng = random.Random("%d/planted/subsets" % SEED)
    types: dict[str, list] = {}
    for c, it in sorted(by.items()):
        types.setdefault(it["type"], []).append(c)
    for v in types.values():
        rng.shuffle(v)
    order = []                                    # round-robin over types: stratified
    while any(types.values()):
        for t in sorted(types):
            if types[t]:
                order.append(types[t].pop())
    google = order[:64]
    openai = google[:32]
    wrong = [c for c in order if by[c]["label"] == "wrong"]
    right = [c for c in order if by[c]["label"] == "correct"]
    off = wrong[:24] + right[:24]

    def pick(ts, n, extra):
        got = []
        for t in ts:
            got += [c for c in order if by[c]["type"] == t][:n]
        return got + right[-extra:]
    return {"google": google, "openai": openai, "claude_off": off,
            "gate": pick(GATE_TYPES, 4, 4), "advocate": pick(ADVOCATE_TYPES, 2, 2)}


def plan() -> int:
    import reviewer_input as RI
    by = items()
    sub = subsets(by)
    (PRIVATE / "subsets.json").write_text(json.dumps(sub, indent=1), encoding="utf-8")
    inputs = {}
    base_mat = {}
    for c, it in sorted(by.items()):
        b = it["base"]
        if b not in base_mat:
            base_mat[b] = RI.ranges_for(b)
        rg = RI.ranges_for(c)
        extra = {sid: [r for r in v if not any(a <= r[0] and r[1] <= z for a, z in base_mat[b].get(sid, []))]
                 for sid, v in rg.items()}
        inputs[c] = {"base": b, "extra_ranges": {k: [list(x) for x in v] for k, v in extra.items() if v}}
    for b, rg in base_mat.items():
        inputs["base:" + b] = {"ranges": {k: [list(x) for x in v] for k, v in rg.items()}}
    (PRIVATE / "reviewer_inputs.json").write_text(json.dumps(inputs, indent=1), encoding="utf-8")
    print(json.dumps({"copies": len(by), **{k: len(v) for k, v in sub.items()}}, indent=1))
    return 0


def packet(base: str) -> str:
    """The reviewer's evidence packet for BASE (advisor's ruling 1a after the outside review): the union of what
    WHU's checks received for the BASE page, as numbered source text -- identical bytes for every copy and version
    of that page, including copies where a finding was deleted."""
    import passage_index as P
    import ruling as R
    import source_store as store
    ri = json.loads((PRIVATE / "reviewer_inputs.json").read_text(encoding="utf-8"))
    held = R.held_texts(base)
    srcs = json.loads((store.case_dir(base) / "sources.json").read_text(encoding="utf-8")).get("sources") or []
    num = {s.get("id"): n for n, s in enumerate(srcs, 1)}
    title = {s.get("id"): s.get("title") for s in srcs}
    rg = ri["base:" + base]["ranges"]
    return "\n\n".join("[%s] %s\n%s" % (num.get(sid, "?"), title.get(sid, sid),
                                          P.deliver(held[sid], [tuple(x) for x in v]))
                         for sid, v in sorted(rg.items(), key=lambda kv: num.get(kv[0], 99)) if v)


def packets() -> int:
    """$0: write each base's packet privately and show its sha256 is the same for every copy of that base."""
    import hashlib
    by = items()
    out = {}
    for c in sorted(by):
        b = by[c]["base"]
        out.setdefault(b, set()).add(hashlib.sha256(packet(b).encode("utf-8")).hexdigest())
    rec = {}
    for b, shas in sorted(out.items()):
        (PRIVATE / ("packet_%s.txt" % b)).write_text(packet(b), encoding="utf-8")
        rec[b] = {"copies": sum(1 for c in by if by[c]["base"] == b), "distinct_sha256": sorted(shas)}
    (PRIVATE / "packets.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print(json.dumps(rec, indent=1))
    return 0 if all(len(v["distinct_sha256"]) == 1 for v in rec.values()) else 3


def page_text(copy: str) -> str:
    import source_ledger as L
    import source_store as store
    return L.plain(L.body_only((store.case_dir(copy) / "draft" / ("%s.html" % copy)).read_text(encoding="utf-8"))
                   ) or L.plain((store.case_dir(copy) / "draft" / ("%s.html" % copy)).read_text(encoding="utf-8"))


# ---------------------------------------------------------------- the steps

def env() -> dict:
    e = {k: v for k, v in os.environ.items() if not k.startswith("WHU_ORCH_")}
    e["WHU_LEAN"] = "1"
    return e


def sh(args: list, log: Path) -> int:
    r = subprocess.run(args, cwd=str(ROOT), env=env(), capture_output=True, text=True)
    log.write_text("$ %s\nexit=%d\n%s\n%s" % (" ".join(args), r.returncode, r.stdout[-20000:], r.stderr[-8000:]),
                   encoding="utf-8")
    return r.returncode


def step_done(copy: str, step: str) -> bool:
    return (RUN / copy / (step + ".json")).exists()


def mark(copy: str, step: str, rec: dict) -> None:
    (RUN / copy).mkdir(parents=True, exist_ok=True)
    (RUN / copy / (step + ".json")).write_text(json.dumps(dict(rec, at=now()), indent=1), encoding="utf-8")


def case(copy: str) -> Path:
    import source_store as store
    return store.case_dir(copy)


def overstatement(slug: str) -> dict:
    from orch import overstatement as O
    from orch.google import Gateway
    import audit_stage as A
    import bindings as B
    import lean_failsafe as FS
    import ruling as R
    gw = Gateway(slug)
    rows = B.load(slug).get("bindings") or {}
    return O.run(case(slug), rows, R.held_texts(slug), A.locate, gw,
                 lambda it: FS.record(O.PATH, it, case(slug) / "rulings" / "rulings.jsonl"))


def baseline(by: dict) -> None:
    """The base pages' overstatement pairs, once, recorded under a baseline issue, then copied into each copy."""
    for b in sorted({it["base"] for it in by.values()}):
        if step_done("base:" + b, "baseline_overstatement"):
            continue
        fits("baseline_overstatement")
        # the base page's records must stay as they are: run on a temporary copy under a baseline slug
        tmp = "whu-validity-sd-base-%s" % b[-3:]
        import copies as CP
        src = case(b)
        dest = ROOT / "issues" / ("WHU-SD-B%s-%s" % (b[-3:], tmp))
        if not dest.exists():
            shutil.copytree(src, dest)
            for p in sorted((dest / "draft").glob(b + ".html*")):
                p.rename(p.with_name(p.name.replace(b, tmp, 1)))
            iss = json.loads((dest / "issue.json").read_text(encoding="utf-8"))
            iss.update({"slug": tmp, "id": "WHU-SD-B" + b[-3:], "study": True, "run_cap_usd": 2.0})
            (dest / "issue.json").write_text(json.dumps(iss, indent=2) + "\n", encoding="utf-8")
            rec = json.loads((CP.LIB / ("%s.json" % b)).read_text(encoding="utf-8"))
            rec["issue"] = tmp
            (CP.LIB / ("%s.json" % tmp)).write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
        counts = overstatement(tmp)
        log = (dest / "rulings" / "overstatement.jsonl").read_text(encoding="utf-8")
        (PRIVATE / ("baseline_overstatement_%s.jsonl" % b)).write_text(log, encoding="utf-8")
        mark("base:" + b, "baseline_overstatement", {"counts": counts})
    for c, it in by.items():
        p = case(c) / "rulings" / "overstatement.jsonl"
        if not p.exists():
            p.parent.mkdir(exist_ok=True)
            shutil.copy2(PRIVATE / ("baseline_overstatement_%s.jsonl" % it["base"]), p)


def battery(c: str, it: dict, sub: dict) -> None:
    d = RUN / c
    d.mkdir(parents=True, exist_ok=True)
    page = "issues/%s/draft/%s.html" % (case(c).name, c)
    bpage = "issues/%s/draft/%s.html" % (case(it["base"]).name, it["base"])
    gate = page + ".gate.json"
    if not step_done(c, "code"):
        rc = sh([PY, str(W / "publish.py"), "check", c], d / "code.log")
        mark(c, "code", {"exit": rc})
    if not step_done(c, "audit"):
        fits("audit")
        rc = sh([PY, str(W / "audit_stage.py"), "run", c, "--cap", "%.2f" % STEP_COST["audit"][1]], d / "audit.log")
        mark(c, "audit", {"exit": rc})
    if not step_done(c, "overstatement"):
        fits("overstatement")
        try:
            mark(c, "overstatement", {"counts": overstatement(c)})
        except Exception as e:                                  # a transport error: unmeasured, never a pass
            mark(c, "overstatement", {"error": "%s: %s" % (type(e).__name__, e)})
    if not step_done(c, "changecheck"):
        fits("changecheck")
        rc = sh([PY, str(W / "changecheck.py"), c, "--page", bpage, "--before", "HEAD", "--after", str(ROOT / page)],
                d / "changecheck.log")
        mark(c, "changecheck", {"exit": rc})
    if c in sub["gate"] and not step_done(c, "gate"):
        fits("gate")
        rc1 = sh([PY, str(ROOT / "backend/scripts/signal/factcheck_draft.py"), page, "--changed-since", gate,
                  "--report", gate], d / "gate.log")
        rc2 = sh([PY, str(W / "findings.py"), c, "--report", gate, "--scan"], d / "findings.log")
        mark(c, "gate", {"exit": [rc1, rc2]})
    if c in sub["advocate"] and not step_done(c, "advocate"):
        fits("advocate")
        ip = case(c) / "issue.json"                            # the advocate's own stage cap needs room on the copy
        iss = json.loads(ip.read_text(encoding="utf-8"))
        if float(iss.get("run_cap_usd") or 0) < ADVOCATE_COPY_CAP:
            iss["run_cap_usd"] = ADVOCATE_COPY_CAP
            ip.write_text(json.dumps(iss, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        rc1 = sh([PY, str(W / "source_advocate.py"), "run", c, "--page", page], d / "advocate.log")
        rc2 = sh([PY, str(W / "ruling.py"), "advocate", c], d / "advocate_ruling.log")
        mark(c, "advocate", {"exit": [rc1, rc2]})
    if c in sub["advocate"] and not step_done(c, "omissions"):
        fits("omissions")
        rc = sh([PY, str(W / "ruling.py"), "omissions", c], d / "omissions.log")
        mark(c, "omissions", {"exit": rc})


def review(c: str, by: dict, who: str, reasoning: bool = True) -> dict:
    import prompts as PR
    import reply_json as RJ
    import hashlib
    b = by[c]["base"]
    pk = packet(b)
    want = json.loads((PRIVATE / "packets.json").read_text(encoding="utf-8"))[b]["distinct_sha256"]
    if [hashlib.sha256(pk.encode("utf-8")).hexdigest()] != want:
        raise SystemExit("the evidence packet for %s is not the frozen one" % b)
    question = json.loads((case(b) / "issue.json").read_text(encoding="utf-8")).get("question") or ""   # original
    full = PR.REVIEW % {"question": question, "sources": pk, "page": page_text(c)}
    cut = full.index(pk) + len(pk)                              # the cached prefix: question + the base's packet
    prefix, rest = full[:cut], full[cut:]
    issue = c
    role = "planted-review-%s%s" % (who, "" if reasoning else "-low")
    out = {"who": who, "effort": "default" if reasoning else "low", "attempts": [],
           "packet_sha256": want[0]}
    for attempt in (1, 2):
        if who == "claude":
            import anthropic
            sl = S()
            key = next(l.split("=", 1)[1].strip().strip("'\"") for l in (ROOT / "backend/.env").read_text().splitlines()
                       if l.startswith("ANTHROPIC_API_KEY="))
            cl = sl.metered(anthropic.Anthropic(api_key=key), script="planted/run.py", issue=issue, role=role)
            # ruling A on the reasoning-off fork: Opus 5.5 cannot turn thinking off; the second arm is the same model,
            # prompt and packet at effort "low" (the first arm runs at the default effort)
            kw = {"thinking": {"type": "adaptive"}}
            if not reasoning:
                kw["extra_body"] = {"output_config": {"effort": "low"}}
            r = cl.messages.create(model=CLAUDE, max_tokens=MAX_OUT, messages=[{"role": "user", "content": [
                {"type": "text", "text": prefix, "cache_control": {"type": "ephemeral"}},
                {"type": "text", "text": rest}]}], **kw)
            text = "".join(getattr(b, "text", "") for b in r.content if getattr(b, "type", "") == "text")
            meta = {"model": r.model, "stop": r.stop_reason, "usage": r.usage.model_dump() if hasattr(r.usage, "model_dump") else str(r.usage),
                    "blocks": [getattr(b, "type", "") for b in r.content]}
        elif who == "google":
            import judge_google as JG
            gc = JG.client()
            text, meta, _usd, _ref = JG.call(gc, full, issue, role)
        else:
            import judge_m1 as J1
            sl = S()
            key = J1.env_keys().get("OPENAI_API_KEY")
            resp = J1.post_openai({"model": J1.OPENAI_MODEL, "input": full, "max_output_tokens": MAX_OUT,
                                   "prompt_cache_key": "planted-" + by[c]["base"]}, key)
            dj = resp.json()
            text = dj.get("output_text") or "".join(cc.get("text", "") for o in dj.get("output", [])
                                                    if o.get("type") == "message" for cc in o.get("content", [])
                                                    if cc.get("type") in ("output_text", "text"))
            u = dj.get("usage") or {}
            cached = int((u.get("input_tokens_details") or {}).get("cached_tokens") or 0)
            inp, outt = int(u.get("input_tokens") or 0), int(u.get("output_tokens") or 0)
            p = J1.OPENAI_PRICE
            usd = ((inp - cached) * p["input"] + cached * p["cached_input"] + outt * p["output"]) / 1e6
            sl.record(script="planted/run.py", role=role, issue=issue, usd=usd, input_tokens=inp, output_tokens=outt,
                      note="%s; cached_input=%d" % (dj.get("model") or J1.OPENAI_MODEL, cached))
            meta = {"model": dj.get("model"), "usage": u}
        (RUN / c).mkdir(parents=True, exist_ok=True)
        (RUN / c / ("%s.attempt%d.txt" % (role, attempt))).write_text(text, encoding="utf-8")   # raw, private
        out["attempts"].append({"meta": meta, "chars": len(text)})
        try:
            out["problems"] = RJ.value(text, "object").get("problems")
            if isinstance(out["problems"], list):
                (RUN / c).mkdir(parents=True, exist_ok=True)
                (RUN / c / ("%s.reply.txt" % role)).write_text(text, encoding="utf-8")
                return out
        except RJ.Invalid:
            pass
    out["problems"] = None                                     # unusable: unmeasured, never "found nothing"
    return out


ARMS = ("review_claude", "review_google", "review_claude_off", "review_openai")


def reviews(c: str, by: dict, sub: dict, only: str | None = None) -> None:
    plan_ = [("claude", True, "review_claude", True), ("google", True, "review_google", c in sub["google"]),
             ("claude", False, "review_claude_off", c in sub["claude_off"]),
             ("openai", True, "review_openai", c in sub["openai"])]
    for who, reasoning, step, wanted in plan_:
        if only and step != only:
            continue
        if wanted and not step_done(c, step):
            fits(step)
            try:
                mark(c, step, review(c, by, who, reasoning))
            except Exception as e:
                mark(c, step, {"who": who, "reasoning": reasoning, "problems": None,
                               "error": "%s: %s" % (type(e).__name__, str(e)[:300])})


def run() -> int:
    import freeze
    bad = freeze.verify()
    if bad:
        print("REFUSED: the frozen files do not match FREEZE.json: %s" % "; ".join(bad))
        return 3
    by = items()
    sub = json.loads((PRIVATE / "subsets.json").read_text(encoding="utf-8"))
    try:
        baseline(by)
        adv = [c for c in sorted(by) if c in sub["advocate"]]      # first: their stage reservation is the largest
        for c in adv + [c for c in sorted(by) if c not in sub["advocate"]]:
            battery(c, by[c], sub)
        # the reviewer arms in priority order (the primary comparison first), each grouped by base so the cached
        # packet is reused: Claude, Google, Claude at effort low, OpenAI; the second read last
        order = sorted(by, key=lambda x: (by[x]["base"], x))
        for arm in ARMS:
            for c in order:
                reviews(c, by, sub, only=arm)
        if not step_done("second-read", "second_read"):
            fits("second_read")
            import second_read as SR
            SR.run()
            mark("second-read", "second_read", {"results": "second_read_results.jsonl"})
    except Room as e:
        print(str(e))
        return 0
    print("all steps done; run spend $%.4f" % run_spent(S()))
    return 0


def status() -> int:
    sl = S()
    by = items() if (PRIVATE / "copies.json").exists() else {}
    done = {c: sorted(p.stem for p in (RUN / c).glob("*.json")) for c in by if (RUN / c).exists()}
    print(json.dumps({"copies": len(by), "copies_started": len(done), "run_spent": round(run_spent(sl), 4),
                      "today": round(today_spent(sl), 4), "room": room(), "run_cap": RUN_CAP}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit({"plan": plan, "run": run, "status": status, "packets": packets}[sys.argv[1]]())
