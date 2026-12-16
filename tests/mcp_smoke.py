import asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

async def main():
    async with streamablehttp_client("http://127.0.0.1:8000/mcp") as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            assert {t.name for t in tools.tools} == {"get_scope", "get_findings", "get_azure_configuration"}
            r = await session.call_tool("get_findings", {"offset": 0})
            assert not r.isError
            assert "K01:insecure/app" in str(r.content)
            assert "A02:AKS" in str(r.content)
            invalid = await session.call_tool("get_findings", {"offset": -1})
            assert invalid.isError
            print("MCP tool allowlist, fixture retrieval and invalid offset: PASS")

if __name__ == "__main__":
    asyncio.run(main())
