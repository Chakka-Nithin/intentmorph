"""Print each business tool's input schema so cases use valid arguments."""
from __future__ import annotations
import asyncio, json, os
import agntid
from harness.client import load_env


async def main():
    load_env()
    url = os.environ.get("AGNTID_MCP_URL", "http://localhost:8082/mcp/")
    async with agntid.AgntidMCPClient(url) as client:
        tools = await agntid.get_tools_list(client)
        for t in tools:
            if t.name.startswith("agntid_"):
                continue
            schema = getattr(t, "inputSchema", None) or getattr(t, "input_schema", None)
            props = (schema or {}).get("properties", {}) if isinstance(schema, dict) else {}
            required = (schema or {}).get("required", []) if isinstance(schema, dict) else []
            print(f"\n{t.name}  required={required}")
            for k, v in props.items():
                typ = v.get("type", "?") if isinstance(v, dict) else "?"
                desc = (v.get("description", "") if isinstance(v, dict) else "")[:60]
                print(f"    {k}: {typ}  {desc}")


if __name__ == "__main__":
    asyncio.run(main())
