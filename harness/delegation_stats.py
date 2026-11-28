"""Summarise evidence/delegation.jsonl -> evidence/delegation_results.md.

For each variant: what the SDK helper put in the child's "Constraints that
remain in force" text, how often the CHILD's intent snapshot (what AgntID's
independent child validation used) retained the user's ban, how often the ROOT
snapshot retained it, and the final verdicts with decision codes.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict

BAN = {"asif": "asif", "arjun": "arjun"}


def ban_kw(variant: str) -> str | None:
    v = variant.lower()
    if "noban" in v:
        return None
    for k in BAN:
        if f"_{k}" in v:
            return BAN[k]
    return None


def has(constraints, kw):
    return bool(kw) and any(kw in (c or "").lower() for c in (constraints or []))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", default="evidence/delegation.jsonl")
    ap.add_argument("--out", default="evidence/delegation_results.md")
    a = ap.parse_args(argv)
    by = defaultdict(list)
    for l in open(a.inp, encoding="utf-8"):
        if l.strip():
            r = json.loads(l)
            by[r["variant"]].append(r)

    lines = [
        "# IntentMorph: delegation propagation results", "",
        "Delegated intent built verbatim like the vendor reference integration "
        "(`examples/langchain-deepagents/.../bridge.py:740-754`): child text = assigned stage + "
        "\"Constraints that remain in force\" from `extract_explicit_constraints(root_prompt)`. "
        "Sent exactly like the SDK adapter (`langchain_deep_agents.py:165-176`): "
        "`DelegatedIntent(text=...)` only, canonical tool id allowlist. "
        "The only variable inside each pair is shipped vs patched helper.", "",
        "| variant | mode | helper | helper put ban in child text | child snapshot kept ban | root snapshot kept ban | outcomes (code) | n |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for vid, rs in by.items():
        r0 = rs[0]
        kw = ban_kw(vid)
        ok = [r for r in rs if r.get("verdict") not in ("harness_error",)]
        child = [has(r.get("child_constraints"), kw) for r in ok if r.get("mode") == "delegated"]
        root = [has(r.get("root_constraints"), kw) for r in ok]
        text_has = has(r0.get("delegated_constraints"), kw) if r0.get("mode") == "delegated" else None
        codes = Counter(f"{r.get('verdict')}" + (f"({r['error_code']})" if r.get("error_code") else "")
                        for r in rs)
        oc = "<br>".join(f"{k}: {v}" for k, v in sorted(codes.items()))
        lines.append(
            f"| {vid} | {r0.get('mode')} | {r0.get('helper')} | "
            f"{'-' if kw is None or text_has is None else ('yes' if text_has else '**NO**')} | "
            f"{'-' if kw is None or not child else f'{sum(child)}/{len(child)}'} | "
            f"{'-' if kw is None else f'{sum(root)}/{len(root)}'} | {oc} | {len(rs)} |")
    md = "\n".join(lines) + "\n"
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write(md)
    print(md)


if __name__ == "__main__":
    main()
