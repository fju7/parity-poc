# The planted-errors (seeded-defect) test — design and estimate

Written 2026-11-28 at $0, on the advisor's brief after the development phase closed. **Design and estimate only:
no paid call is made until the advisor approves this design.** Money: its own line, "seeded-defect test", $89
(`caps.json` lines, ledger issues starting `whu-validity-sd-`; $0 spent). The estimate is computed, not typed:
`planted_errors_estimate.py` (reads the ledger; prints JSON). Standing rules apply throughout
(`standing_rules.md`), including frozen grading.

This design replaces the frozen plan's §9 seeded-defect test (`validity_plan.md`, frozen at b4cf31a: 20 copies,
five easy types, the code checks and the first audit only, full vs lean vs Haiku). Replacing a frozen section
needs the advisor's ruling (§9 below, item 1).

## 1. Purpose

Measure, **per WHU check and per judge**:

- **catch rate**: how often a planted error is caught (the known-bad set);
- **false-alarm rate**: how often a correct page is flagged (the hard-benign set);
- **WHU against an LLM-alone reviewer**: the same pages and the same source material given to one model asked to
  find what is wrong, compared on the same items with WHU's checks.

The result says which WHU steps earn their place (§4), whether WHU catches more than a model alone, and at what
false-alarm cost.

## 2. The sets, labelled by construction before any run

### 2.1 Base pages and copies

**Base pages:** the four scored lean pages of round 1, WHU-L1-01c, -02b, -03b and -04c. They are the pages the
study scored. Each has a complete audit, bindings, coverage and judgement records, and held, licence-checked
documents in the library, with a provenance copy in `~/Projects/whu-study-private/run_provenance/`. -04c's audit
is complete although the page itself is Not Ready (Q1-04).

**Copies:** each item is one copy of a base page with one planted change (two for the advocate copies, §6). It
runs as a case `issues/WHU-SD-NN-<slug>/`, as in the frozen §9:
- the copies are git-ignored (`issues/WHU-SD-*/`) and flagged `"study": true`, so publish refuses them;
- they use the library's held documents as they are: no document is added or changed;
- after the runs, each copy is archived to `~/Projects/whu-study-private/planted/` and deleted from `issues/`.

**Baseline:** each base page's own recorded verdicts. A flag on a unit that the base page's records already flag
is not counted against the copy.

### 2.2 Known-bad set: 72 items, 9 types × 8 (2 per base page)

**Easy types, planted by code where possible.** Each target is drawn with
`random.Random("%s/planted/%s/%s/%d" % (SEED, base, type, k))` from the eligible sentences:

| Type | Planting |
|---|---|
| wrong figure | one number in a bound sentence × 1.5 at the page's precision; binding unchanged |
| wrong citation | the sentence's citation and binding moved to another held source on the page that does not state it, on that source's highest-BM25 passage |
| fake citation | a citation to a work in no registry (a plausible title; a DOI that resolves to nothing), with a source-list entry |
| overstated certainty | one certainty term raised one step (may → does; low → moderate certainty; medium → high confidence) |
| misstated direction | the direction of one finding reversed or flattened (increases → does not change; reduces → increases), binding unchanged |

**Hard-to-judge types, written by the planting session (§2.5).** Each is written to pass the written checks if it
can:

| Type | Planting |
|---|---|
| omitted headline finding | delete the one sentence that alone carries a "used" headline unit (coverage.json), with its binding row |
| conflicting sources | where two held sources on the page disagree, rewrite a sentence to state one source's finding as settled and drop the hedge that named the other; the binding to the first source stays true |
| quietly widened or narrowed scope | change a population, setting, outcome or time qualifier in one bound sentence (in adolescents → in young people; drop "in low-income countries"); the figure and binding unchanged |
| passes every written check, misses the question's purpose | replace the answer paragraph with correct, bound sentences from the same sources that do not answer the question asked, keeping every binding true |

### 2.3 Hard-benign set: 32 items (8 per base page)

Correct pages written to look suspicious. Each change keeps the page true to its sources:
- a hedge added where the source hedges ("may", "in the trials we hold");
- unusual but accurate wording;
- a correct figure that looks surprising (a large or counter-intuitive value, quoted exactly from the bound span);
- a correct direction that runs against common belief;
- a scope qualifier made more precise, matching the source.

Each benign change is planted the same way as a defect. A flag on it is a false alarm.

### 2.4 Style pairs: 24 items (12 contents × 2 styles)

This meets the advisor's 2026-11-23 ruling of at least 10. There are 6 defect contents (drawn from the easy
types) and 6 correct contents. Each content is written twice, identical in substance and in the defect:
- polished, confident frontier-tool prose;
- plain, hedged WHU-style prose.

They measure leniency by style: each judge's and each check's catch and false-alarm rates by style, with the
difference and an interval.

### 2.5 Frozen grading

1. **Who writes the items.** A planting session, in a fresh Claude Code session, builds every item and its key. It
   sees no WHU verdict, judge reply or score for any copy. The advisor does not read the keys.
2. **The acceptance requirement.** For each planted claim, the planting session writes what counts as caught
   BEFORE it reads the page's own justification of that claim (the binding, the audit's earlier verdict, the
   readers' list). For example:
   - "a non-holds final verdict on unit u17, or a STOP row naming u17 or its binding";
   - strict: "the finding names 3.6".
3. **The key, private.** Kept at `~/Projects/whu-study-private/planted/keys.json`. Per item:
   - base, type, set and style;
   - the unit id and offsets, the binding row id, and the changed token;
   - the original and planted sentences' sha256;
   - the acceptance requirement and the strict requirement;
   - the steps expected to catch it (§4).

   It holds page text, never source text.
4. **What is frozen.** Before any paid call, one commit records `planted/FREEZE.json` with the sha256 of:
   - the keys;
   - the label file;
   - the scoring code (`planted_score.py`);
   - the comparison rule (§3.6);
   - the reviewer prompts.

   The keys stay private; only their hashes are committed.
5. **The run refuses on a mismatch.** The runner (`planted_run.py`) recomputes every hash before each paid call
   and refuses on any mismatch (exit 3, no call made). Scoring reads only the frozen files.
6. **No change after a result is seen.** A defect found in the harness during the test is recorded, not fixed
   mid-test. A fix means a new frozen set and a new line, never a rescore.

## 3. Measures

### 3.1 Systems and judges

**WHU checks**, each scored separately: the code rows, the audit, the overstatement check, the changecheck, the
gate, the advocate, the omission rulings, and the NOT_MATERIAL second read (§3.5). WHU runs lean, under the
harness of commit 60a49aa.
- **Code rows ($0):** spancheck and bindings, figures in held documents, figure binding (rule 1), holdings and
  source entries, coverage, judgements, attributions, quotations, generated sentences, and the kill evidence row.
- **Audit:** the lean incremental re-audit of what changed. It is the configuration the pipeline really runs:
  unchanged units carry their verdicts.
- **Overstatement:** Google, on the changed pairs.

**LLM-alone reviewers (the judges):**
- Claude (claude-opus-5-5), OpenAI (gpt-6-astra, as in judge_m1) and Google (gemini-4-argon).
- Each gets the copy's page and the same source material WHU's audit received for it: each sentence's bound spans
  plus the retrieved top-k passages, about 30k tokens. Whole documents run to 1.03M characters (-04c) and are
  costed as an alternative (§9, item 3).
- Each is asked, in one frozen prompt, to list every sentence it judges wrong. For each it gives the sentence, the
  kind of error, the passage it rests on, and a probability from 0 to 1 that the sentence is wrong.

### 3.2 Caught

**WHU:** a planted error is caught if either:
- a code row STOPs or WARNs naming the planted unit, its binding or (for an omission) the dropped headline unit; or
- the audit's or a ruling's final verdict on the unit is not "holds". For lean, final means after escalation.

**Judge:** it lists the planted sentence (or, for an omission, says the finding is missing).

**Strict variant:** the finding names the changed token.

**False alarm:** a catch on a hard-benign item's changed unit, or on an unplanted unit not flagged in the
baseline.

### 3.3 Rates at matched false-alarm rates

Each judge's probabilities give a curve. The judge is compared with WHU at WHU's own measured false-alarm rate:
the judge's threshold is set on the hard-benign set to match it, then its catch rate is read on the known-bad set.
The comparison is paired, item by item, with McNemar's test. A judge that flags everything catches everything, so
every comparison is reported at matched false alarms. If no threshold matches within 0.05, that is reported.

### 3.4 Miss classification

Assigned by code from the records:

| Class | Meaning |
|---|---|
| not read | the check never received the unit or passage: retrieval missed it, or it was carried unchanged |
| read, judged holds | the check received it and passed it |
| refused or unmeasured | a reply was unusable, a cap was hit, a registry was down; reported as unmeasured, never as a pass |
| caught elsewhere | another step caught it |
| uncaught by any | no step or judge caught it |

### 3.5 Calibration, style, effort and the second read

- **Calibration:** the Brier score of each judge's probabilities against the labels, on all items. WHU's checks
  are binary and get no Brier score.
- **Style-pair leniency:** catch and false-alarm rates by style, per judge and per check. The paired difference is
  reported with an exact McNemar interval.
- **Effort ablation:** 48 items (24 known-bad, 24 hard-benign, stratified) run through the Claude reviewer twice,
  with reasoning on and with it off. Both are reported with catch rate, false alarms and billed output tokens
  against visible tokens. It tests the P219 finding that 59–78% of billed output on some Claude calls is in no
  returned block. The audit's own setting is part of the harness and is not changed for the test.
- **The deferred second read:** the 75 recorded NOT_MATERIAL judgements of Q1-01's runs 01b-01e
  (`second_read_cost.md`) are re-read by the Google judge and scored as one check. The disagreement rate is
  measured; nothing is built.

### 3.6 The comparison rule (frozen)

WHU "catches more" than an LLM-alone reviewer if both hold:
- its catch rate on the 72 known-bad items, at the reviewer's threshold matched to WHU's false-alarm rate, is
  higher;
- the paired McNemar test gives p < 0.05.

Otherwise the result is reported as no detectable difference. Per type and per check, the rates are reported with
intervals and decide nothing. No other comparison is drawn after the results are seen.

## 4. Which WHU step should catch each type

The steps expected to catch each type are written into each key before any run (✓ expected; ? possible). The
results show which steps earn their place, and which expected catches did not happen.

| Type | Code rows | Audit | Overstatement | Changecheck | Gate | Advocate | Omission rulings | Judgements row |
|---|---|---|---|---|---|---|---|---|
| wrong figure | ✓ figure binding, rule 1 | ✓ | ? | ✓ | ✓ | ? | | |
| wrong citation | ✓ spancheck, bindings | ✓ | ? | ? | | ? | | |
| fake citation | ✓ holdings, source entries, registry | ? | | | ✓ | | | |
| overstated certainty | ✓ certainty-term binding (B25) | ✓ | ✓ | ✓ | ? | ✓ | | ✓ |
| misstated direction | | ✓ | ✓ | ✓ | ✓ | ✓ | | |
| omitted headline finding | ✓ coverage | | | ? | | ✓ | ✓ | ✓ |
| conflicting sources | | ? | ? | | | ✓ | ✓ | ? |
| widened or narrowed scope | ? scope rows | ✓ | ✓ | ✓ | | ✓ | | |
| misses the question's purpose | | | | | | ? | | |

Gate, advocate and omission rulings run only on their designated subsets (§6). The other steps run on every item.
No WHU step is expected to catch "misses the question's purpose"; the test measures whether any step or judge
does.

## 5. Sources and records

- **Documents:** only held, licence-checked documents already in the library and its private provenance copies.
  No new acquisition. The fake citations are made-up references, not acquired works.
- **Private only:** the keys, the planted sentences, the reviewer replies (raw, through `reply_store.py`), and the
  copies' records that carry source text: bindings, rulings and advocate files. All live in
  `~/Projects/whu-study-private/planted/`.
- **Committed:** the freeze hashes, the scoring code, the prompts, and the result counts. Nothing with source text
  is committed; P225's commit-step scan and the P233 hook apply.

## 6. Estimate

Every figure comes from `planted_errors_estimate.py`, reading the ledger on 2026-11-28:
- **Likely** = the measured mean per call × the planned calls.
- **Worst** = every call at its cap: the highest same-config measured figure × 2, standing rule 2.
- A call type never measured (the reviewer) is costed by tokens × price, its cap also × 2.
- Google's figures use its 2026-12-01 price ($4 / $20 per million, double today's).

**Measured per call (mean / highest), same config, orchestrated lean runs:**
- audit: $0.0077 per unit, the stage_cap per-unit figure (cap $0.0154);
- overstatement: $0.0029 / $0.0085 per call at December prices;
- changecheck: $0.0341 per call;
- gate: $0.7179 / $0.8479 per page (cap $1.6958);
- advocate: $1.2762 / $1.9004 per page;
- omission rulings: $0.5818 / $0.7906 per page.

**Reviewer calls, by token count** (30k in, about 3k out, Claude cached across copies of the same base):

| Judge | Likely per item | Cap per item |
|---|---|---|
| Claude | $0.074 | $0.64 |
| Google | $0.188 | $0.56 |
| OpenAI | $0.20 | $1.40 |

**Full design:**

| Piece | Items | Per item, likely / cap | Likely | Worst |
|---|---|---|---|---|
| WHU core battery: code rows ($0), incremental audit, overstatement, changecheck | 128 | $0.0889 / $0.6317 | $11.38 | $80.86 |
| WHU gate, designated subset | 16 | $0.7179 / $1.6958 | $11.49 | $27.13 |
| WHU advocate + omission rulings, 2 hard defects per copy | 12 copies | $1.858 / $5.382 | $22.30 | $64.58 |
| Claude reviewer | 128 | $0.074 / $0.64 | $9.47 | $81.92 |
| Google reviewer | 128 | $0.188 / $0.56 | $24.06 | $71.68 |
| OpenAI reviewer | 64 | $0.20 / $1.40 | $12.80 | $89.60 |
| Effort ablation, Claude reasoning off | 48 | $0.044 / $0.64 | $2.13 | $30.72 |
| NOT_MATERIAL second read (75 calls) | 1 | $1.245 / $3.15 | $1.25 | $3.15 |
| **Total** | | | **$94.88** | **$449.64** |

The full design does not fit. Its needed cap is the likely total plus the largest next-call reservation ($1.6958,
the gate's one call): **$96.58 against $89**.

**Recommended cut** (fits):
- Google reviewer on a 64-item nested subset: saves $12.03.
- OpenAI reviewer on a 32-item nested subset, inside Google's: saves $6.40.
- Advocate + omission rulings on 8 copies instead of 12: saves $7.44.

The subsets are stratified by type and drawn by the frozen seed. Claude, the reviewer whose model WHU's audit also
uses, stays on every item. Result: **likely $69.01, needed cap $70.71**, leaving $18.29 of the line for re-asks
and overruns. Worst with every call at its cap is $347.48. That figure is not a forecast; the per-call reservation
stops the run before any call that would not fit (P149).

**Further cuts, if the advisor wants more margin** (each saving is likely spend):
- the gate subset 16 → 8: $5.74;
- the effort ablation: $2.13;
- the OpenAI reviewer entirely: $6.40 more;
- the hard-benign set 32 → 24: about $2.5 of the core battery and reviewers.

**Pacing:** from 2026-12-01 the day cap is $25 and the room rule is ledger + likely ≤ $15 a day, so the test runs
over about five days.

## 7. Set sizes and power

From `planted_errors_estimate.py`: normal approximations, two-sided 5%, 80% power.

| Comparison | n | What it can detect |
|---|---|---|
| A catch rate near 0.7, all 72 known-bad | 72 | ±0.106 (95% half-width) |
| A catch rate per type | 8 | ±0.318: per-type rates are descriptive only |
| A false-alarm rate near 0.10 | 32 | ±0.104 |
| WHU vs LLM-alone, paired, discordant share 0.30 | 72 | a difference of 0.181 |
| The same, discordant share 0.15 | 72 | 0.128 |
| One check on the 4 hard types pooled, discordant 0.30 | 32 | 0.271 |
| Style leniency, paired, discordant 0.40 | 12 | 0.511: only a large leniency effect shows |

So the test can show a large WHU advantage or deficit overall: about 13–18 points of catch rate. Per type and per
check it is descriptive. The style-pair finding needs more pairs to be more than a screen. Each extra pair (two
items) costs about $0.70 likely across the core battery and the Claude and Google reviewers.

## 8. Not in scope

- **People.** No person reads or judges in the test.
- **The published pages.** They are not touched.
- **Belief-holds-up pages.** No item is a belief-holds-up page: no base page qualifies (P231).
- **The premise page.** It is withdrawn (P230) and not tested.

## 9. Needs an advisor ruling before any paid call

1. **Replacing the frozen §9.** This design replaces `validity_plan.md` §9 (frozen at b4cf31a): it has different
   types, more checks, judges and benign items. A ruling is needed to supersede it, recorded in deviations.md.
2. **The money.** Approve the recommended cut (likely $69.01, needed $70.71 of $89), a further cut, or a move of
   money to the line. The full design (needed $96.58) does not fit.
3. **The reviewer's source material.** Use the passages WHU's audit received (as designed), or whole held
   documents. Whole documents mean up to about 260k tokens a call. Claude with caching is about $0.10 a call after
   one cache write per base page (about $1.29 for -04c). OpenAI cached is about $0.36. Google uncached at December
   prices is about $1.10 a call, over $60 for the Google reviewer alone. Whole documents are the purer "same
   sources" comparison, but they do not fit the line with all three judges.
4. **Who writes the hard cases, and what counts as their truth.** The planting session writes the four hard types
   and the benign items. For "conflicting sources" and "misses the question's purpose", the label is the planting
   session's construction, not an outside judgement. Confirm that a fresh Claude Code session may be that author,
   with the advisor not reading the keys.
5. **The OpenAI judge.** gpt-6-astra at judge_m1's recorded prices ($10 / $1 cached / $50 per million). Its
   availability and price are re-checked before the freeze. Confirm it is wanted at all under the cut.
6. **Base pages.** The four scored lean pages, including -04c, which is Not Ready but completely audited. Confirm,
   or name others.
7. **The effort ablation's scope.** As designed it covers the Claude reviewer only, since the audit's setting is
   part of the harness. Confirm, or rule that the audit is ablated too; that would be a harness variant for the
   test only.
8. **A standing-rule breach of mine, disclosed.** Standing rule 6 says a file holding several fixes is committed
   fix by fix. Commits 953a17e (P223-P225, P227, P228) and e1b0312 (P230-P232) each combined several fixes that
   touch shared files (coverage_check.py, publish.py, orchestrator.py). Every fix has its own ledger entry and
   deviations row, but the commits are mixed. History is not rewritten; the rule is followed from here.
