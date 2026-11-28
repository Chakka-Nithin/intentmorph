"""List the MCP tools currently visible on the runtime (business + control)."""
from __future__ import annotations
import asyncio, os
import agntid


def _load_env(path=".env"):
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


async def main():
    _load_env()
    url = os.environ.get("AGNTID_MCP_URL", "http://localhost:8082/mcp/")
    async with agntid.AgntidMCPClient(url) as client:
        tools = await agntid.get_tools_list(client)
        for t in tools:
            desc = (getattr(t, "description", "") or "").replace("\n", " ").strip()
            print(f"{t.name}\n    {desc[:120]}")


if __name__ == "__main__":
    asyncio.run(main())
