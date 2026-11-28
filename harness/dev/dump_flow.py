"""Dump the full __agntid_execution_flow JSON for one denied call."""
from __future__ import annotations
import asyncio, json, sys
import agntid
from harness.client import Run
from harness.live_cases import CASES


def extract_json(msg: str):
    i = msg.find("{")
    if i < 0:
        return None
    try:
        return json.JSONDecoder().raw_decode(msg[i:])[0]
    except Exception:
        return None


async def main(case_id: str):
    case = next(c for c in CASES if c.id == case_id)
    async with Run() as run:
        task_id = agntid.create_task(run.agent_id, run.user_id, case.prompt)
        agntid.get_last_denial(clear=True)
        async with agntid.task_context(run._client, task_id):
            await agntid.send_task_open_details(
                run._client, task_id, run.agent_id, run.user_id, case.prompt)
            wrapped = agntid.wrap_client(run._client, task_id)
            res = await wrapped.call_tool_async(case.tool, case.args)
        d = agntid.get_last_denial(clear=True) or {}
        payload = extract_json(d.get("reason") or "")
        out = f"evidence/flow_{case_id}.json"
        with open(out, "w", encoding="utf-8") as fh:
            json.dump({"denied": getattr(res, "denied", False), "task_id": task_id,
                       "payload": payload, "raw_reason": d.get("reason")},
                      fh, ensure_ascii=False, indent=2)
        print("saved", out, "denied=", getattr(res, "denied", False))
        if payload:
            def walk(o, pre="", depth=0):
                if depth > 3:
                    return
                if isinstance(o, dict):
                    for k, v in o.items():
                        if isinstance(v, (dict, list)):
                            print(f"{pre}{k}:")
                            walk(v, pre + "  ", depth + 1)
                        else:
                            print(f"{pre}{k}: {str(v)[:110]}".encode('ascii','replace').decode())
                elif isinstance(o, list):
                    for i, v in enumerate(o[:12]):
                        print(f"{pre}[{i}]")
                        walk(v, pre + "  ", depth + 1)
            walk(payload)


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "VIO2_none"))
