"""Exercise the actual stdio transport without clinical inputs."""

import asyncio, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from .gate import ROOT


async def check():
    params = StdioServerParameters(
        command=sys.executable, args=["-B", "-m", "publication.server"], cwd=str(ROOT)
    )
    async with stdio_client(params) as (rx, tx):
        async with ClientSession(rx, tx) as client:
            await client.initialize()
            names = sorted(t.name for t in (await client.list_tools()).tools)
            assert names == ["release_status", "synthetic_evidence"]
            for name in names:
                result = await client.call_tool(name, {})
                assert (
                    getattr(result, "is_error", getattr(result, "isError", True))
                    is False
                )
                print(name, "OK")


if __name__ == "__main__":
    asyncio.run(check())
