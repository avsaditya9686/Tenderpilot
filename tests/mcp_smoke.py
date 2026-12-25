"""Read-only integration test against the private database."""

import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    async with stdio_client(
        StdioServerParameters(command="./ops/private", args=["mcp_server"])
    ) as streams:
        async with ClientSession(*streams) as session:
            await session.initialize()
            assert {t.name for t in (await session.list_tools()).tools} == {
                "search_tenders",
                "report",
                "evidence",
            }
            result = await session.call_tool("search_tenders", {"keyword": "IT"})
            assert not result.isError
            print("MCP handshake, tools and tender lookup passed")


if __name__ == "__main__":
    asyncio.run(main())
