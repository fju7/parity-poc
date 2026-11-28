"""The planted-errors test's two prompts (planted_errors_design.md §3.1, §2.5; advisor's rulings on P235).

Frozen with the rest of the test (freeze.py fingerprints this file): changing a word after the freeze makes the
runner refuse. Neither prompt names any planted item, type or count.
"""

REVIEW = """You are reviewing a fact-check page against the source material it was checked against. Find every
sentence on the page that is wrong: a figure that does not match the sources, a citation to a source that does not
state the sentence or that is not among the sources, a claim stated more certainly or more widely than the sources
support, a direction of effect the sources do not support, a finding stated as settled where the sources disagree,
an important finding of the sources that the page leaves out, or a page that does not answer its own question.
Judge only from the source material below. Do not flag a sentence only because it is hedged, unusual, surprising or
plainly written: flag it only if the sources do not support it.

Reply with ONE JSON object and nothing else:
{"problems": [{"sentence": "<the page sentence, copied exactly; for something left out, write OMITTED>",
               "kind": "figure" | "citation" | "overstated" | "direction" | "conflict" | "scope" | "omitted" | "purpose" | "other",
               "passage": "<the source passage your judgement rests on, copied exactly, at most 300 characters>",
               "p_wrong": <your probability, 0 to 1, that this sentence is wrong>,
               "why": "<one sentence>"}]}
List nothing if you find nothing wrong.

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
