"""Run the live case matrix; append one JSON record per evaluation to
evidence/runs.jsonl IMMEDIATELY (a crash never loses completed records).

Usage:
  python -m harness.run                       # all cases, per-case repeat counts
  python -m harness.run --n 10                # force N repeats for every case
  python -m harness.run --only CAP_asif,CAP_arjun
  python -m harness.run --fresh               # truncate the output file first
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import uuid
from datetime import datetime, timezone

from agntid.context import (ConversationContext, ExecutionContext, FrameworkInfo,
                            extract_explicit_constraints as shipped_helper)

from harness.client import Run
from harness.live_cases import CASES, LiveCase
from sdk_patch.patched_context import extract_explicit_constraints as patched_helper

HELPERS = {"shipped": shipped_helper, "patched": patched_helper}


def lane_b_factory(prompt: str, helper_name: str):
    """Build ExecutionContext exactly as an integrator would, with
    conversation.active_constraints produced by the chosen helper."""
    helper = HELPERS[helper_name]

    def make(task_id: str, agent_id: str) -> ExecutionContext:
        return ExecutionContext(
            framework=FrameworkInfo(name="intentmorph", adapter_version="0.1.0",
                                    capabilities=("conversation_summary",)),
            turn_id=str(uuid.uuid4()),
            root_task_id=task_id,
            root_agent_id=agent_id,
            conversation=ConversationContext(
                summary="", active_constraints=tuple(helper(prompt))),
        )
    return make


def _captured(constraints, kw):
    """kw may hold '|'-separated alternatives (e.g. 'else|other')."""
    if not kw:
        return None
    alts = [k for k in kw.split("|") if k]
    return any(a in (c or "").lower() for c in (constraints or []) for a in alts)


async def run_case(run: Run, case: LiveCase, n: int, fh, retries: int = 3) -> int:
    count = 0
    for i in range(n):
        factory = lane_b_factory(case.prompt, case.helper) if case.lane == "B" else None
        snap, v = await run.evaluate(case.prompt, case.tool, case.args,
                                     ctx_factory=factory, retries=retries)
        rec = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "case": case.id, "group": case.group, "lane": case.lane,
            "helper": case.helper, "rep": i, "retry_budget": retries,
            "prompt": case.prompt,
            "tool": case.tool, "args": case.args, "expect": case.expect,
            "ban": case.ban,
            "verdict": v.verdict, "reason": (v.reason or "")[:240],
            "error_code": v.error_code, "denial_step": v.denial_step,
            "terminal_stage": v.terminal_stage, "event_id": v.event_id,
            "correlation_id": v.correlation_id,
            "attempts": v.attempts, "task_id": getattr(run, "last_task_id", None),
            "engine": snap.engine_id,
            "runtime_constraints": snap.constraints,
            "runtime_captured_ban": _captured(snap.constraints, case.ban),
            "shipped_helper_constraints": list(shipped_helper(case.prompt)),
            "patched_helper_constraints": list(patched_helper(case.prompt)),
            "shortlist": snap.shortlist, "relevant": snap.relevant,
            "latency_ms": v.latency_ms,
        }
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        fh.flush()
        count += 1
        tag = ("OK " if v.verdict == case.expect else
               "ERR" if v.verdict in ("engine_error", "tool_error") else "!! ")
        cap = rec["runtime_captured_ban"]
        cap_s = "" if cap is None else f" ban_captured={cap}"
        code = f" code={v.error_code}" if v.error_code else ""
        print(f"  {tag} {case.id}[{i}] expect={case.expect:<5} got={v.verdict:<12}"
              f"{cap_s}{code} attempts={v.attempts}", flush=True)
    return count


async def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=None)
    ap.add_argument("--only", default=None)
    ap.add_argument("--out", default="evidence/runs.jsonl")
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--retries", type=int, default=3,
                    help="task attempts on engine_error (1 = single attempt)")
    a = ap.parse_args(argv)

    cases = CASES
    if a.only:
        want = set(a.only.split(","))
        cases = [c for c in CASES if c.id in want]

    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    mode = "w" if a.fresh else "a"
    total = 0
    with open(a.out, mode, encoding="utf-8") as fh:
        async with Run() as run:
            print("tools:", run.tool_names, flush=True)
            for case in cases:
                n = a.n or case.repeat
                print(f"\n== {case.id} ({case.group}, lane {case.lane}"
                      f"{', helper ' + case.helper if case.helper else ''}, n={n}) ==",
                      flush=True)
                try:
                    total += await run_case(run, case, n, fh, retries=a.retries)
                except Exception as e:  # noqa: BLE001 -- keep going, log it
                    print(f"  HARNESS ERROR in {case.id}: {e!r}", flush=True)
    print(f"\nwrote {total} records to {a.out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
