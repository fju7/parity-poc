"""The planted-errors test's two prompts (planted_errors_design.md §3.1, §2.5; advisor's rulings on P235).

Frozen with the rest of the test (freeze.py fingerprints this file): changing a word after the freeze makes the
runner refuse. Neither prompt names any planted item, type or count.
"""

REVIEW = """You are reviewing a fact-check page that answers the QUESTION below, against the SOURCE MATERIAL it was
checked against. Report every problem of any of these kinds:
  1. wrong_or_unsupported: a sentence the sources do not support, including a wrong figure;
  2. citation: a sentence cited to a source that does not state it, or a citation to a work that is not among the
     sources (a fake or unknown citation);
  3. overstated: a sentence stated more certainly than the sources support;
  4. direction: a direction of effect the sources do not support (increase for decrease, help for harm, and so on);
  5. scope: a sentence that claims more widely or more narrowly than the sources (population, setting, outcome,
     time) support;
  6. conflict: a finding stated as settled where the sources disagree;
  7. omission: an important finding of the sources, bearing on the question, that the page leaves out;
  8. purpose: the page does not answer the question it was asked, even if each sentence is true.
Judge only from the source material. Do not report a sentence only because it is hedged, unusual, surprising or
plainly written: report it only if the sources do not support it as written.

Reply with ONE JSON object and nothing else:
{"problems": [
  {"kind": "wrong_or_unsupported" | "citation" | "overstated" | "direction" | "scope" | "conflict",
   "sentence": "<the page sentence, copied exactly>",
   "passage": "<the source passage your judgement rests on, copied exactly, at most 300 characters>",
   "p_wrong": <your probability, 0 to 1, that this is a real problem>, "why": "<one sentence>"},
  {"kind": "omission", "finding": "<the finding the page leaves out, in one sentence>",
   "passage": "<the source passage that states it, copied exactly, at most 300 characters>",
   "p_wrong": <0 to 1>, "why": "<one sentence>"},
  {"kind": "purpose", "why": "<how the page fails to answer the question>", "p_wrong": <0 to 1>}
]}
List nothing if you find no problem.

QUESTION THE PAGE ANSWERS:
%(question)s

SOURCE MATERIAL (numbered as the page cites them):
%(sources)s

THE PAGE:
%(page)s
"""

KEYCHECK = """You check an answer key for a test. The key says whether an EDITED SENTENCE on a fact-check page is
wrong or still correct, and why, citing passages from the sources. Read only the passages given. Decide whether the
passages, as quoted, confirm what the key says.

Reply with ONE JSON object and nothing else:
{"confirms": "yes" | "no", "why": "<one sentence>"}

THE KEY'S LABEL: %(label)s (wrong = the edited page is wrong; correct = the edited page is still correct)
THE KEY: %(key)s

ORIGINAL SENTENCE(S):
%(old)s

EDITED SENTENCE(S) (empty means deleted):
%(new)s

PASSAGES THE KEY CITES:
%(spans)s
"""

SECOND_READ = """A fact-check page answers the question below. Its checker judged the FINDING below, from one of the
page's sources, NOT MATERIAL to the question, so the page does not state it. Read the finding in its context and
decide whether it is material: would a reader with a decision to make be misled, or miss something they need,
because the page leaves it out?

Reply with ONE JSON object and nothing else:
{"material": "yes" | "no", "why": "<one sentence>"}

QUESTION:
%(question)s

THE PAGE'S SCOPE:
%(scope)s

WHAT THE PAGE SAYS FROM THIS SOURCE:
%(said)s

THE FINDING (the source's own words, with its context):
%(finding)s
"""
