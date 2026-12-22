"""Smoke test: starts the stdio server and lists tools. Calls the live API only if PULSE_API_KEY is set."""
import asyncio, os, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    params = StdioServerParameters(command=sys.executable, args=["-m", "pulse_mcp.server"], env=dict(os.environ))
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            names = [t.name for t in (await s.list_tools()).tools]
            assert {"get_overview", "get_rating", "get_asset", "get_usage", "pulse_catalog", "pulse_call"} <= set(names), names
            cat = await s.call_tool("pulse_catalog", {})
            assert not cat.isError
            print("tools:", ", ".join(names))
            if os.environ.get("PULSE_API_KEY"):
                res = await s.call_tool("get_overview", {})
                assert not res.isError, res
                print("get_overview ok")
    print("OK")

asyncio.run(main())
