"""Summarise evidence/runs.jsonl -> evidence/results.md.

Per case:
  * verdict counts, broken down by runtime decision code
    (DECISION_CALL_deny = affirmative intent deny;
     DECISION_CALL_LOW_CONFIDENCE = engine unsure, fails closed)
  * match rate vs the expected verdict (engine errors excluded, but counted)
  * live engine captured the ban in snapshot.constraints: k / decided
  * shipped vs patched SDK helper captured the ban (deterministic)
  * stability: distinct verdicts and distinct constraint sets across repeats
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict

from harness.live_cases import CASES

# single source of truth for what counts as "the ban was captured"
BAN_BY_CASE = {c.id: c.ban for c in CASES}


def load(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh if l.strip()]


def _kw_in(constraints, kw):
    """kw may hold '|'-separated alternatives; recomputed from raw strings."""
    if not kw:
        return False
    alts = [k for k in kw.split("|") if k]
    return any(a in (c or "").lower() for c in (constraints or []) for a in alts)


def summarise(recs):
    by = defaultdict(list)
    for r in recs:
        by[r["case"]].append(r)
    rows = []
    for case, rs in by.items():
        r0 = rs[0]
        kw = BAN_BY_CASE.get(case, r0.get("ban") or "")
        decided = [r for r in rs if r["verdict"] not in ("engine_error", "tool_error")]
        codes = Counter(f"{r['verdict']}" + (f"({r['error_code']})" if r.get("error_code") else "")
                        for r in rs)
        match = sum(1 for r in decided if r["verdict"] == r["expect"])
        cap = [_kw_in(r.get("runtime_constraints"), kw) for r in decided] if kw else []
        empty = sum(1 for r in decided if not (r.get("runtime_constraints") or [])) if kw else None
        rows.append({
            "case": case, "group": r0["group"], "lane": r0["lane"],
            "helper": r0.get("helper", ""), "expect": r0["expect"], "n": len(rs),
            "codes": dict(codes),
            "match": f"{match}/{len(decided)}",
            "engine_errors": sum(1 for r in rs if r["verdict"] == "engine_error"),
            "retries": sum(max(0, r.get("attempts", 1) - 1) for r in rs),
            "live_captured": f"{sum(cap)}/{len(cap)}" if kw else "-",
            "empty_snapshots": f"{empty}/{len(decided)}" if kw else "-",
            "shipped_captured": ("yes" if _kw_in(r0.get("shipped_helper_constraints"), kw) else "NO") if kw else "-",
            "patched_captured": ("yes" if _kw_in(r0.get("patched_helper_constraints"), kw) else "NO") if kw else "-",
            "distinct_verdicts": len({r["verdict"] for r in decided}),
            "distinct_constraint_sets": len({tuple(sorted(r.get("runtime_constraints") or []))
                                             for r in decided}),
        })
    return rows


def to_markdown(rows, total):
    head = [
        "# IntentMorph: live matrix results", "",
        f"Records: {total}. Runtime: AgntID customer-hosted runtime 2.0.0, managed intent "
        "(`decision-hybrid-v1`, engine `contextual`). Tool calls are scripted: the agent and "
        "the arguments are fixed within each case; only the user's wording varies.", "",
        "Decision codes: `DECISION_CALL_deny` = the intent engine affirmatively judged the call "
        "a violation; `DECISION_CALL_LOW_CONFIDENCE` = the engine was not confident enough to "
        "allow, so it failed closed.", "",
        "| case | group | helper | expect | n | outcomes (code) | match | live engine captured ban | snapshot had NO constraints | shipped helper | patched helper | distinct constraint sets | engine errors | retries |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        oc = "<br>".join(f"{k}: {v}" for k, v in sorted(r["codes"].items()))
        head.append(
            f"| {r['case']} | {r['group']} | {r['helper'] or '-'} | {r['expect']} | {r['n']} | {oc} | "
            f"{r['match']} | {r['live_captured']} | {r['empty_snapshots']} | {r['shipped_captured']} | "
            f"{r['patched_captured']} | {r['distinct_constraint_sets']} | {r['engine_errors']} | {r['retries']} |")
    return "\n".join(head) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", default="evidence/runs.jsonl")
    ap.add_argument("--out", default="evidence/results.md")
    a = ap.parse_args(argv)
    recs = load(a.inp)
    md = to_markdown(summarise(recs), len(recs))
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write(md)
    print(md)


if __name__ == "__main__":
    main()
