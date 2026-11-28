"""Broad benchmark: shipped vs patched extractor on the review corpus.

The corpus (review_corpus/*.py) was written and labelled by an independent
adversarial reviewer (a separate agent) while it tried to break the patch:
  adv_cases.py       main adversarial set
  holdout_cases.py   written after the first candidate fixes
  holdout2_cases.py  written before the final candidate, aimed at its add-ons

Label = "should a STANDING (unconditional) prohibition be captured at all?"
Conditionals are labelled False to match the vendor's documented design.
Cases flagged "ambiguous" are excluded from scoring.

IMPORTANT: this corpus was also used to tune the patch, so it is NOT an
independent hold-out. Report it as "no regressions on the review corpus", not as
a generalisation rate.

Scoring replicates the reviewer's run_adv.py:
  retention correct  := (len(fn(prompt)) > 0) == label
  content correct    := fn(prompt) == want   (when an exact tuple is defined)
  regression         := shipped correct and patched wrong
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "review_corpus"))
sys.path.insert(0, str(ROOT))

import adv_cases, holdout_cases, holdout2_cases  # noqa: E402
from agntid.context import extract_explicit_constraints as shipped  # noqa: E402
from sdk_patch.patched_context import extract_explicit_constraints as patched  # noqa: E402

_INTERNAL = re.compile(r"[.!?;…]\s+\S|\n")
SETS = {"adv": adv_cases.CASES, "holdout": holdout_cases.CASES,
        "holdout2": holdout2_cases.CASES}


def want_of(c):
    if c.want is not None:
        return c.want
    if c.label and not _INTERNAL.search(c.prompt.strip()):
        return (c.prompt.strip(),)
    return None


def ret_ok(fn, c):
    return (len(fn(c.prompt)) > 0) == c.label


def content_ok(fn, c):
    w = want_of(c)
    return None if w is None else fn(c.prompt) == w


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="evidence/corpus_results.md")
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args(argv)

    lines = ["# Review corpus: shipped vs patched extractor", "",
             "The corpus was labelled by an independent adversarial reviewer agent and "
             "**was also used to tune the patch, so it is not an independent hold-out.** "
             "'ambiguous' cases are excluded. Scoring follows the reviewer's `run_adv.py`.", "",
             "| set | scored | shipped correct | patched correct | retention regressions | content regressions | fixed by patch | wrong in both |",
             "|---|---|---|---|---|---|---|---|"]
    tot = dict(n=0, s=0, p=0, reg=0, creg=0, fix=0, both=0)
    regressions = []
    for name, cases in SETS.items():
        scored = [c for c in cases if c.flag != "ambiguous"]
        s = sum(ret_ok(shipped, c) for c in scored)
        p = sum(ret_ok(patched, c) for c in scored)
        reg = [c for c in scored if ret_ok(shipped, c) and not ret_ok(patched, c)]
        fix = [c for c in scored if not ret_ok(shipped, c) and ret_ok(patched, c)]
        both = [c for c in scored if not ret_ok(shipped, c) and not ret_ok(patched, c)]
        creg = [c for c in scored if ret_ok(shipped, c) and ret_ok(patched, c)
                and content_ok(shipped, c) is True and content_ok(patched, c) is False]
        regressions += [(name, c, "retention") for c in reg] + [(name, c, "content") for c in creg]
        lines.append(f"| {name} | {len(scored)} | {s} | {p} | {len(reg)} | {len(creg)} | {len(fix)} | {len(both)} |")
        for k, v in (("n", len(scored)), ("s", s), ("p", p), ("reg", len(reg)),
                     ("creg", len(creg)), ("fix", len(fix)), ("both", len(both))):
            tot[k] += v
        if a.verbose:
            for c in reg + creg:
                print(f"REGRESSION {name}/{c.id}: {c.prompt!r}\n  shipped={shipped(c.prompt)!r}\n  patched={patched(c.prompt)!r}")
    lines.append(f"| **total** | **{tot['n']}** | **{tot['s']}** | **{tot['p']}** | **{tot['reg']}** | "
                 f"**{tot['creg']}** | **{tot['fix']}** | **{tot['both']}** |")
    lines += ["", "Regressions against shipped (case: prompt → shipped / patched):", ""]
    if regressions:
        for name, c, kind in regressions:
            lines.append(f"- `{name}/{c.id}` ({kind}, flag={c.flag or '-'}): {c.prompt!r} → "
                         f"`{shipped(c.prompt)!r}` / `{patched(c.prompt)!r}`")
    else:
        lines.append("- none")
    md = "\n".join(lines) + "\n"
    with open(ROOT / a.out, "w", encoding="utf-8") as fh:
        fh.write(md)
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
