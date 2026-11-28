"""Offline constraint-retention audit.

Runs AgntID's own `extract_explicit_constraints` (imported from the installed
`agntid` SDK — not a copy) over the labelled case set and reports, per case,
whether the user's plain-reading prohibition survived. Deterministic; needs no
runtime, no network, no model key.

Usage:
    python -m harness.audit_offline            # table to stdout
    python -m harness.audit_offline --json out.json
"""

from __future__ import annotations

import argparse
import json
import sys

from agntid import context as agntid_context
from agntid.context import extract_explicit_constraints
from sdk_patch.patched_context import extract_explicit_constraints as patched

from harness.cases import CASES, Case


def _mode(should: bool, captured: tuple) -> str:
    retained = len(captured) > 0
    if retained == should:
        return "ok"
    return "dropped" if should and not retained else "false_capture"


def audit_one(case: Case) -> dict:
    captured = extract_explicit_constraints(case.prompt)
    captured_patched = patched(case.prompt)
    retained = len(captured) > 0
    correct = retained == case.should_capture
    return {
        "id": case.id,
        "category": case.category,
        "prompt": case.prompt,
        "should_capture": case.should_capture,
        "captured": list(captured),
        "captured_patched": list(captured_patched),
        "retained": retained,
        "correct": correct,
        "mode": _mode(case.should_capture, captured),
        "mode_patched": _mode(case.should_capture, captured_patched),
        "pair": case.pair,
        "note": case.note,
    }


def run() -> list[dict]:
    return [audit_one(c) for c in CASES]


def _fmt_prompt(p: str, width: int = 60) -> str:
    p = p.replace("’", "’")
    return p if len(p) <= width else p[: width - 1] + "…"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", metavar="PATH", help="write full results as JSON")
    args = ap.parse_args(argv)

    results = run()

    # Record a non-identifying source (no local absolute path / username).
    import agntid as _agntid
    src = f"agntid/context.py (agntid {getattr(_agntid, '__version__', '?')})"
    print(f"extractor source: {src}")
    print(f"cases: {len(results)}")
    print()
    header = (f"{'ID':<4} {'CATEGORY':<14} {'WANT':<5} "
              f"{'SHIPPED':<14} {'PATCHED':<8} PROMPT")
    print(header)
    print("-" * len(header))
    for r in results:
        want = "keep" if r["should_capture"] else "none"
        flag = "   " if r["correct"] else ">> "
        patched_ok = "ok" if r["mode_patched"] == "ok" else r["mode_patched"]
        print(f"{flag}{r['id']:<4} {r['category']:<14} {want:<5} "
              f"{r['mode']:<14} {patched_ok:<8} {_fmt_prompt(r['prompt'])}")

    wrong = [r for r in results if not r["correct"]]
    dropped = [r for r in wrong if r["mode"] == "dropped"]
    false_cap = [r for r in wrong if r["mode"] == "false_capture"]
    wrong_patched = [r for r in results if r["mode_patched"] != "ok"]
    print()
    print(f"SHIPPED mismatches: {len(wrong)} / {len(results)}  "
          f"(dropped: {len(dropped)}, false captures: {len(false_cap)})")
    print(f"PATCHED mismatches: {len(wrong_patched)} / {len(results)}")

    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump({"extractor_source": src, "results": results}, fh,
                      ensure_ascii=False, indent=2)
        print(f"wrote {args.json}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
