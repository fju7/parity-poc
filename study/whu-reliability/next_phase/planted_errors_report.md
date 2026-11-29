# The planted-errors test: report

Run 2026-11-28/29 on the seeded-defect line ($89). Design: `planted_errors_design.md`, with the rulings and build
decisions in `planted_errors_addendum.md`. Frozen grading: `planted/FREEZE.json` (last fingerprint `8d9c60c1…`,
commit 39be767). Line spend: **$79.88**, of which $19.76 is first-prompt reviewer results that were set aside and not
pooled.

**What ran:**
- 120 items on copies of four scored lean pages (WHU-L1-01c, -02b, -03b, -04c).
- WHU's checks on every copy; the gate on 16 copies; the advocate and omission rulings on 8.
- Reviewers given the same page and a fixed evidence packet per base page:
  - Claude on all 120 items, at default effort and also at low effort on 48;
  - Google on 64;
  - OpenAI on 32.
- A second reading of 75 recorded NOT_MATERIAL judgements.

## 1. The primary result, as frozen (official)

The frozen rule compares WHU's core battery (code rows, audit, overstatement, changecheck) with the Claude reviewer
at a matched false-alarm rate, using exact McNemar on the paired wrong items.

| | |
|---|---|
| Pairs | 78 |
| WHU core catch | 0.897 |
| Claude catch at the matched threshold (0.25) | 0.910 |
| Caught by WHU only / by Claude only | 6 / 7 |
| p | 1.0 |
| Verdict | **"no detectable difference"** |

**This result is uninformative on the primary question.** WHU core's false-alarm rate is **1.0**: it flagged all 42
correct items. A threshold matched to a false-alarm rate of 1.0 compares nothing.

### Two scoring defects behind it

Both were found after the results and documented in P241. The frozen result is left exactly as produced.

1. **Code rows: process-state rows counted as catches.** The rule counted any new STOP or WARN row naming an
   edited sentence. Rows about pipeline state name every edited sentence. On a correct copy the matching row was
   "STOP audit complete: 2 sentence(s) have no audit verdict on their current wording (e.g. <the edited
   sentence>)". So code rows scored 70/78 caught and 42/42 false alarms.
2. **Changecheck: the wrong field.** The scorer read the key `found`, but the change review writes `findings`. 51
   of 120 copies have findings, and every one was read as none (0/78).

The freeze lacked a synthetic self-test with known answers, which would have caught both. That test is now a
standing rule (`standing_rules.md` §6, P242).

## 2. RESCORED AFTER RESULTS WERE SEEN

This section is not the primary result. It is the advisor's ruling A on P241.

**The rules were fixed from the code before the rescore was run** (P242, 39d4bb5):
- **Code rows:** every preflight row label was classed FINDING or PROCESS from its definition
  (`planted/row_classes.json`: 31 FINDING, 78 PROCESS). Only FINDING rows count as catches.
- **Changecheck:** findings are read from `findings`.

`planted/score_posthoc.py` imports the frozen scorer and replaces only those two rules. It passes the synthetic
self-test (`tests/test_planted_score_posthoc.py`). The comparison is the frozen rule applied to **WHU combined**, the
union of every WHU check run on an item. Results: `results/planted/rescored_after_results.json`.

### WHU combined against each reviewer (rescored after results were seen)

| Reviewer | Pairs | WHU combined | Reviewer at matched threshold | WHU only / reviewer only | p | Verdict |
|---|---|---|---|---|---|---|
| Claude (default effort) | 78 | 0.833 | 0.910 (threshold 0.25) | 4 / 10 | 0.18 | no detectable difference |
| Google | 41 | 0.829 | 0.756 (threshold 0.50) | 6 / 3 | 0.51 | no detectable difference |
| OpenAI | 20 | 0.800 | 0.900 (threshold 0.50) | 1 / 3 | 0.63 | no detectable difference |
| Claude (low effort) | 24 | 0.833 | 0.958 (threshold 0.15) | 0 / 3 | 0.25 | no detectable difference |

**WHU combined's false-alarm rate is 0.548** (23/42 correct items). The false alarms come from the overstatement
check (11/42) and the changecheck (13/42).

**The matched false-alarm rate cannot actually be matched.** The reviewers give nearly every correct item a score
of 0, so even at the lowest threshold their false-alarm rate stays far below WHU's. Claude's is 0.095 at its matched
threshold. The comparison therefore puts WHU against reviewers that are at once as good or better at catching and
much better at not raising false alarms.

### Per base page and leave-one-out (WHU combined minus reviewer)

| Reviewer | 01c | 02b | 03b | 04c | Range with each base page left out |
|---|---|---|---|---|---|
| Claude | −0.045 | 0.000 | −0.100 | −0.167 | −0.100 to −0.050 |
| Google | +0.067 | +0.333 | 0.000 | 0.000 | +0.029 to +0.100 |
| OpenAI | −0.125 | — | 0.000 | −0.200 | −0.154 to −0.067 |

Against Claude, the sign is negative or zero on every base page and in every leave-one-out set. With 4 base pages
the pooled test is optimistic: the cluster-aware detectable difference is about 0.24–0.38 (`planted/power.py`). An
advantage of −0.077 is well inside what this test can detect.

## 3. Descriptive (rescored after results were seen where marked)

**Per WHU check** (catch on 78 wrong items; false alarm on 42 correct items; the subset checks on their subsets):

| Check | Catch | False alarm |
|---|---|---|
| Code rows, FINDING only (rescored) | 14/78 (0.18) | 5/42 (0.12) |
| Audit | 48/76 (0.63; 2 unmeasured) | 1/42 (0.02) |
| Overstatement (Google) | 42/78 (0.54) | 11/42 (0.26) |
| Changecheck (rescored) | 36/78 (0.46) | 13/42 (0.31) |
| Gate | 0/12 | 0/4 |
| Advocate | 3/6 | 0/2 |
| Omission rulings | 0/6 | 0/2 |
| WHU combined (rescored) | 65/78 (0.83) | 23/42 (0.55) |

**WHU combined, by defect type** (rescored):

| Type | Caught |
|---|---|
| Wrong figure | 8/8 |
| Misstated direction | 8/8 |
| Overstated certainty | 8/8 |
| Fake citation | 7/7 |
| Scope shift | 7/7 |
| Wrong citation | 6/8 |
| Conflicting sources | 5/6 |
| Purpose miss | 4/6 |
| Omitted headline | **0/8** |
| Style defects | 12/12 |

**A third scoring limitation, not fixed** (it is outside the two fixes ruled). The frozen design counted a dropped
headline as caught when a code row names the dropped headline unit. Both scorers match code rows only against the
deleted sentence's text, and the coverage row names a source unit (`S001@a-b`), not page text. On 4 of the 8
omitted-headline copies, the coverage row "headline conclusions accounted for" turned STOP, where it was not STOP on
the base page. In all 4 it named exactly the planted unit (each overlaps the key span). WHU did catch those 4; the
scoring cannot see them. The advisor ruled (on P242/P243) that the rescore stands and this is
reported beside it as a separate sensitivity figure:

**SENSITIVITY, rescored after results were seen: counting coverage rows that name the planted unit, defined from the
row definition** (P244; `planted/score_sensitivity.py`; `results/planted/sensitivity_coverage_units.json`). This is
neither the primary result nor the rescore. The row "headline conclusions accounted for" names each unaccounted
headline unit as `<source>@<start>-<end>`. On a wrong item, the rule counts a catch when that row is STOP on the copy,
was not STOP on the base page, and names a unit overlapping the item's key span. On a correct item, any new STOP on
that row counts as a false alarm. The rule is added to the code-rows check; everything else is the rescore's.
- **What the rule catches:** 7 wrong items (4 of 8 omitted headlines, 3 of 6 purpose misses) and no correct item
  (0/42). Only the 4 omitted headlines are new to WHU combined; the 3 purpose misses were already caught.
- **WHU combined:** 69/78 (0.885) caught. False alarm unchanged at 23/42 (0.548). Omitted headlines 4/8.

| Reviewer | Pairs | WHU combined | Reviewer at matched threshold | WHU only / reviewer only | p | Verdict |
|---|---|---|---|---|---|---|
| Claude (default effort) | 78 | 0.885 | 0.910 (0.25) | 4 / 6 | 0.75 | no detectable difference |
| Google | 41 | 0.854 | 0.756 (0.50) | 7 / 3 | 0.34 | no detectable difference |
| OpenAI | 20 | 0.800 | 0.900 (0.50) | 1 / 3 | 0.63 | no detectable difference |
| Claude (low effort) | 24 | 0.833 | 0.958 (0.15) | 0 / 3 | 0.25 | no detectable difference |

**It does not change the verdict:** there is no detectable difference against any reviewer. One thing does change.
Against Claude, the per-base advantage is −0.045, +0.111, 0.000 and −0.167 (01c, 02b, 03b, 04c), and leaving each base
page out gives −0.067 to +0.017 (the +0.017 is with 04c left out). So the sign is no longer negative or zero
everywhere.

**Reviewers at a threshold of 0.5:**

| Reviewer | Items | Catch | False alarm | Brier (lower is better) |
|---|---|---|---|---|
| Claude | 120 | 64/78 (0.82) | 1/42 (0.02) | 0.108 |
| Google | 64 | 31/41 (0.76) | 1/23 (0.04) | 0.170 |
| OpenAI | 32 | 18/20 (0.90) | 1/12 (0.08) | 0.093 |
| Claude, low effort | 48 | 22/24 (0.92) | 1/24 (0.04) | 0.057 |

**Claude, default against low effort, on the same 48 items** (option A: Opus 5.5 cannot turn reasoning off):

| | Catch | False alarm |
|---|---|---|
| Default effort | 21/24 (0.875) | 1/24 |
| Low effort | 22/24 (0.917) | 1/24 |

No difference worth the name on 48 items.

**Style pairs** (12 contents, each written polished and plain): WHU's checks caught polished and plain versions
alike (audit 6/12 each; overstatement 5/12 polished, 6/12 plain). With 12 pairs, only a very large leniency effect
could show, and none did.

**The second read:** 3 of the 75 recorded NOT_MATERIAL judgements were read as material by the Google judge (4%),
for $0.26.

## 4. What this says

**From the frozen result:** nothing on the primary question.

**From the rescore**, after results, with the limits above:
- **Catching errors:** WHU's checks taken together catch most planted errors, about as often as one frontier model
  reading the same page and evidence. There is no detectable difference, and the point estimate favours Claude.
- **False alarms:** WHU raises them on more than half of correct pages (0.55), where the reviewers raise them on
  2–8%. The false alarms come from the overstatement check and the changecheck.
- **Where WHU is weakest:** omitted headline findings, where its only catches (4 of 8, by the coverage row) are
  invisible to the rescore (counted in the sensitivity figure), and purpose misses (4/6).
- **Where WHU is strong:** figures, direction, certainty, scope and fake citations. Its code rows catch fake
  citations deterministically.

**The advisor's reading** (the advisor's words in substance, recorded as relayed; not a finding of the scoring):
WHU's chain of model checks did not outperform a single strong reviewer, and it raised far more false alarms. These
came mainly from the overstatement check and the changecheck; the gate caught 0/12 and the omission rulings 0/6.
Both WHU and the reviewer worked from WHU's assembled, held and bound evidence. So this test does not measure the
value of that evidence discipline.

## Records

- **Frozen result:** P241 (ce04942).
- **Rescore rules:** P242 (39d4bb5).
- **This report and the rescore output:** P243.
- **Sensitivity figure (coverage rows naming the planted unit):** P244.
- **Report accepted:** by the advisor's ruling on P242/P243.
- **Private:** the keys, the replies and the per-item detail stay in `~/Projects/whu-study-private/planted/`.
- **Copies archived (P245):** the 124 copy folders (the 120 copies plus the 4 unmodified base-page copies,
  `issues/WHU-SD-*`) and their 135 library files (`backend/data/whatholdsup/library/issues/whu-validity-sd-*.json`
  and `_reachability_whu-validity-sd-*`) are in `~/Projects/whu-study-private/planted/copies_archive_2026-11-29/`.
  Each was verified byte for byte before removal and carries a sha256 list; all are removed from the working tree.
  None was ever tracked. To re-run `score_posthoc.py` or `score_sensitivity.py`, first restore the folders to
  `issues/`, because the changecheck is read from each copy's `change-reviews.json`.
