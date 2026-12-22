"""Minimal Python client: connect to the local pulse-mcp server and print today's top discussed assets.
Run: PULSE_API_KEY=pk_live_... python examples/agent.py"""
import asyncio, json, os, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    params = StdioServerParameters(command=sys.executable, args=["-m", "pulse_mcp.server"], env=dict(os.environ))
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            res = await s.call_tool("get_rating", {"sort": "discussion", "limit": 5})
            rows = json.loads(res.content[0].text)
            rows = rows["items"] if "items" in rows else rows["rows"]
            for a in rows:
                print(a["symbol"], "mentions 24h:", a["mentions_24h"], "change 24h %:", round(a["chg_24h"], 2))

asyncio.run(main())
