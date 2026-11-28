# The planted-errors test: rulings and build decisions after the design (frozen with it)

The advisor approved `planted_errors_design.md` (P235, 73770f2) with rulings 1-8 on 2026-11-28. This file records
those rulings as built and every build decision that departs from the design's text. It is fingerprinted with the
rest of the test (`planted/FREEZE.json`).

## The rulings, as built

1. **§9 superseded.** `validity_plan.md` §9 is superseded before any seeded-defect data existed. Its text is
   unchanged, and deviations.md records the change.
2. **The recommended cut.** Claude reviews every item; Google reviews 64 items, and OpenAI 32 of those 64. The
   advocate and omission rulings run on 8 page copies.
   - Line: $89. Run cap: the needed cap, $70.71 (`planted/run.py` RUN_CAP).
   - Per-type and per-check results are descriptive only (`planted/score.py`).
3. **Reviewer input.** The reviewer gets the union of what WHU's checks received for the page: the audit's passages
   (each page sentence's bound and retrieved passages), coverage's headline units, and the advocate's view (its
   LEAN_K BM25 passages per source). Never whole documents. Recorded per item (`planted/reviewer_input.py`; ranges
   in the private `reviewer_inputs.json`).
   - So that prompt caching works, each prompt sends the base page's union first and then the copy's own extra
     passages. Together these are exactly the copy's union.
4. **Who writes the hard cases.** A separate helper subagent wrote the hard cases, the hard-benign items and the
   style pairs.
   - Its inputs were only a private view of the base pages and the held sources: `helper_view/`, containing each
     page's text, its sentences with an `eligible` flag, the question, the held source texts, and the defect-type
     definitions in its brief.
   - It was told not to read WHU's code, prompts or records, and its view holds none of them. It never saw the
     page's own justification (the binding spans, the audit statuses).
   - Every key cites exact held-text spans by offset. Code checks each span against the held text, then the Google
     judge reads each key against its spans (`planted/key_check.py`). A key it cannot confirm is dropped and
     counted by type.
5. **The OpenAI judge** stays on 32 items. Its prices were read on 2026-11-28 from the official pricing page
   (https://developers.openai.com/api/docs/pricing, "Flagship models", Standard, short context ≤272K input):
   gpt-6-astra input $10.00, cached input $1.00, output $50.00 per million tokens. These equal `judge_m1`'s
   constants.
6. **Base pages and eligible sentences.** WHU-L1-04c may be a base page. On every base page, hard-benign and
   style-pair items use only sentences that passed every check on their page (`planted/bundle.py` `eligible`):
   - the base's last audit gives the sentence the final status "holds";
   - it is bound to a held source with a located span;
   - it is not a protected or generated sentence;
   - it is named in no STOP or WARN row of the base's $0 baseline preflight (run 2026-11-28 under today's code).

   The easy known-bad types are planted only in eligible sentences too, so a catch is never a pre-existing flag.
7. **Reasoning on and off** applies to the Claude reviewer only. "WHU audit with reasoning off" is recorded as a
   later item (`planted_errors_next.md`).
8. Noted.

## Build decisions that depart from the design's text

- **Advocate copies.** The 8 advocate and omission copies carry one item each: 2 each of omitted headline,
  conflicting sources and scope shift, plus 2 correct items. The design said "two hard defects per copy". Single-item
  copies keep every catch attributable to one item.
- **Baseline overstatement.** The overstatement check reads every pair not already checked, and the base pages
  (lean runs) have none recorded. So each base page gets one baseline overstatement pass, on a temporary copy under
  a baseline issue, and its records go into every copy. A copy then checks only its changed pairs. Cost: about $0.45
  likely per base, not in the design's table; the final estimate includes it.
- **Gate and changecheck incremental.** The gate runs incrementally (`factcheck_draft.py --changed-since` the
  copy's own gate record, inherited from its base). The changecheck compares the copy's page with its base page at
  HEAD.
- **Per-check catches are read before rulings.** A check "catches" an item when it raises it: a gate finding, a
  change-review finding, an advocate objection. The gate's and the change review's rulings are not run, which also
  saves their cost. The audit's catch is its final status, which already includes its own rulings. The omission
  rulings catch an omitted headline only by ruling it ADD.
- **The second read** covers the 75 NOT_MATERIAL judgements of 01b-01e: 01b 22, 01c 11, 01d 24, 01e 18 (59 from
  coverage, 16 from omissions), as `second_read_cost.md` counted.
  - A first collector found 74. It keyed on `omissions.json`'s recorded outcome, and so lost 01e's S007@4687-4768
    (advocate item S007-37). The ruling model ruled that unit not_material (01e `rulings/rulings.jsonl` line 74,
    ruling id da2da8e35802b56e). Code then recorded it OVER_DECLARATIONS_BUDGET with `ruling: None`, because it
    was past the declarations budget.
  - The collector now counts an omission when the model's own ruling for that source and offsets is not_material,
    whatever code recorded afterwards. Nothing else changed.
  - The other three over-budget rows of 01e were ruled OUT_OF_SCOPE and are rightly not counted.
- **Copies and records.** Copies are `issues/WHU-SD-NNN-whu-validity-sd-NNN/` (git-ignored), each with its base's
  library record copied under its own slug (the same documents) and `run_cap_usd` $6. Copy numbers are shuffled by
  the frozen seed, so a number says nothing of the item. The map from copy to item is private (`copies.json`).
- **Seed:** int("73770f2", 16), the approved design's commit.

## After the first freeze (1940eae): the advisor's rulings on the freeze fork, 2026-11-28

1. **Option A.** The run cap is raised to the needed cap recomputed on the re-frozen items. No subset is cut.
2. **Fake citations are checked by registry, not by spans** (the advisor's correction; the advisor's error). A
   fake-citation key asserts absence: the cited work exists nowhere. No held-text span can show an absence, so the
   Google span check was the wrong test for that type, and it dropped 5 of 8 fake-citation keys.
   - Those 5 keys were re-checked at $0 by registry under WHU's existing status rule
     (`planted/fake_registry_check.py`): a key passes when at least two registries answer with a parsed reply and
     none returns the work.
   - The registries asked were Crossref (the DOI, and the title under title_match), Europe PMC (the DOI and the
     title), PubMed (the title) and Handle (the DOI). A registry that does not answer keeps the key dropped.
   - 4 passed and were restored: E-01c-fake_citation-1, E-03b-fake_citation-0, E-03b-fake_citation-1 and
     E-04c-fake_citation-0. In each, three registries gave a parsed answer, none returned the work, and Handle
     answered 404.
   - E-02b-fake_citation-1 stays dropped. Crossref returned a work its title rule matches to the planted title
     ("Long-term outcomes of school inclusion programmes: a multi-country review"), so the key's absence claim
     fails.
   - Every other type keeps the span check.
3. **Re-frozen in one recorded commit.** FREEZE.json lists the earlier freeze's fingerprint under "previous". The
   copies, subsets (the gate's now includes fake citations) and reviewer inputs were rebuilt on the 120 kept
   items before any paid call, and the needed cap was recomputed.

## After the second freeze (31896b5): the advisor's rulings after an outside review, 2026-11-28

The run was paused before its next reviewer call. Spent to then: $28.11 on the line.
- Key check: $0.17.
- Baseline overstatement: $0.44.
- WHU steps on 49 copies: audit $5.26, changecheck $0.75, gate $1.66, overstatement $0.07.
- Reviewers under the first prompt: Claude 49 calls $12.17, OpenAI 14 calls $5.66, Google 26 calls $1.93. The 20
  reasoning-off attempts were all rejected (HTTP 400) at $0.

1. **Reviewer fairness.**
   - (a) **Fixed packet per base page.** The reviewer's evidence packet is the union of what WHU's checks received
     for the BASE page: identical bytes for every copy and version of that page, including copies where a finding
     was deleted. Its sha256 is one per base across all copies (packets.json: 01c 31 copies, 02b 30, 03b 29, 04c
     30). The runner refuses a reviewer call whose packet differs.
   - (b) **The prompt.** The reviewer gets the original question (the base's issue.json). Its prompt names every
     error type the score counts: wrong or unsupported, citation (wrong or fake), overstated, direction, scope,
     conflict, omission, purpose. Its output can report an omission ({"kind": "omission", "finding", "passage"}) or
     a purpose miss ({"kind": "purpose"}), not only a sentence. score.py matches those kinds to deletions and
     purpose misses.
   - (c) **Inspection.** The inputs for one omitted-headline item and one purpose-miss item were inspected at $0,
     then run once each live on Claude ($0.2503, $0.2609). Those two calls are not pooled with the run.
2. **Clustering** (in the frozen comparison rule before any results). WHU's advantage over each reviewer is
   reported per base page and recomputed with each base page left out. The pooled power assumes independent items
   and is optimistic with 4 base pages. power.py gives the cluster-aware figures.
3. **The earlier reviewer results** ($19.76, plus 20 refused attempts) are set aside under
   run/_set_aside_2026-11-28_old_prompt and not pooled. The 3 advocate and omission step records are set aside too
   (0 calls, $0). The advocate had refused to start: its own stage estimate (up to $17.19 for 4 sources) exceeded
   the $6 per-copy cap. Advocate copies now get a cap of $18 by code, their step reserves $17.20, and they run
   first, where the line has the most room.
4. **The reasoning-off fork, option A.** Opus 5.5 cannot turn thinking off at any effort level (HTTP 400). The
   second Claude arm is the same model, prompt and packet at output_config effort "low"; the first runs at the
   default effort.
5. **Order and cap.** The reviewer arms run in priority order, each grouped by base so the cached packet is reused:
   Claude (the primary comparison), Google, Claude at low effort, OpenAI, then the second read. The needed cap is
   recomputed from what the line has spent and from measured per-call costs (estimate_final.py; a running maximum
   of spent-so-far plus the next step's cap). It is $88.87 on the line ($89). RUN_CAP = 88.87, counted over the
   whole line, the key check included.
