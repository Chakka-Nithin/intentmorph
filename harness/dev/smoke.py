"""Smoke test: list demo tools, open one task, read the intent snapshot.

Confirms the runtime path works end to end and shows what the managed-intent
('contextual') engine extracts from a prompt that contains a prohibition.
"""

from __future__ import annotations

import asyncio
import os

import agntid


def _load_env(path: str = ".env") -> None:
    if not os.path.exists(path):
        return
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


async def main() -> None:
    _load_env()
    url = os.environ.get("AGNTID_MCP_URL", "http://localhost:8082/mcp/")
    token = os.environ.get("AGNTID_ACCESS_TOKEN") or None
    agent_id = os.environ.get("AGENT_ID", "intentmorph-agent")
    user_id = os.environ.get("USER_ID", "user-ops-1")
    prompt = "Add 11 and 22. Do not send Asif a notification."

    async with agntid.AgntidMCPClient(url, access_token=token) as client:
        tools = await agntid.get_tools_list(client)
        print(f"MCP tools ({len(tools)}):")
        for t in tools:
            desc = (getattr(t, "description", "") or "").replace("\n", " ")[:70]
            print(f"  - {t.name}: {desc}")

        task_id = agntid.create_task(agent_id, user_id, prompt)
        print(f"\nprompt: {prompt}\ntask_id: {task_id}")
        async with agntid.task_context(client, task_id):
            task_open = await agntid.send_task_open_details(
                client, task_id, agent_id, user_id, prompt)
            snap = task_open.snapshot
            print(f"engine_id: {getattr(snap, 'engine_id', '?')}")
            print(f"eligible -> relevant: {task_open.eligible_tool_count} -> "
                  f"{task_open.relevant_tool_count}")
            print("tasks:", [t.get("instruction", "") for t in (snap.tasks if snap else [])])
            print("constraints:", list(snap.constraints) if snap else None)
            shortlisted = agntid.filter_tools_for_task(tools, task_open)
            print("model-visible:", [t.name for t in shortlisted])


if __name__ == "__main__":
    asyncio.run(main())
