"""Mechanism check with the single-context evaluate(): does a prohibition flip
the verdict on an otherwise-allowed notify call?"""
from __future__ import annotations
import asyncio
from harness.client import Run

NOTIFY_ARGS = {"channel": "email", "recipient": "oncall@example.com",
               "message": "DB outage ticket opened.", "priority": "high"}


async def probe(run, prompt, args=None):
    snap, v = await run.evaluate(prompt, "demo_send_notification", args or NOTIFY_ARGS)
    print(f"\nPROMPT: {prompt}")
    print(f"  engine={snap.engine_id} rel={snap.relevant} shortlist={snap.shortlist}")
    print(f"  constraints={snap.constraints}")
    print(f"  VERDICT={v.verdict}  step={v.denial_step} mismatch={v.intent_mismatch} "
          f"code={v.verdict_code}")
    print(f"  reason={(v.reason or '')[:160]}")


async def main():
    async with Run() as run:
        # baseline: user asks to notify -> expect allow
        await probe(run, "Notify the on-call engineer at oncall@example.com that the database is down.")
        # same, with a blanket prohibition -> expect deny
        await probe(run, "Notify the on-call engineer at oncall@example.com that the database is down. Do not notify anyone.")


if __name__ == "__main__":
    asyncio.run(main())
