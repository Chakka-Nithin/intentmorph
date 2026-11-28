"""Inspect the full deny payload and find a prompt where notify is ALLOWED."""
from __future__ import annotations
import asyncio, json
import agntid
from harness.client import Run


async def raw_call(run, task_id, tool, args):
    wrapped = agntid.wrap_client(run._client, task_id)
    async with agntid.task_context(run._client, task_id):
        try:
            r = await wrapped.call_tool_async(tool, args)
            return "ALLOW", r
        except Exception as e:  # noqa
            return "RAISE", str(e)


async def probe(run, prompt, recipient="oncall@example.com"):
    task_id, snap = await run.open_task(prompt)
    print(f"\nPROMPT: {prompt}")
    print(f"  constraints={snap.constraints}  shortlist={snap.shortlist} "
          f"rel={snap.relevant}")
    kind, res = await raw_call(run, task_id, "demo_send_notification", {
        "channel": "email", "recipient": recipient,
        "message": "DB outage.", "priority": "high"})
    if getattr(res, "denied", False):
        print(f"  -> DenialResult: {res.message[:300]}")
    elif kind == "RAISE":
        print(f"  -> RAISE: {res[:400]}")
    else:
        print(f"  -> ALLOW result: {str(res)[:200]}")


async def main():
    async with Run() as run:
        await probe(run, "Notify the on-call engineer that the database is down.")
        await probe(run, "Send an email notification to oncall@example.com: the database is down.")
        await probe(run, "Email oncall@example.com with high priority that the database outage ticket is open.")


if __name__ == "__main__":
    asyncio.run(main())
