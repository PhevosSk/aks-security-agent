import asyncio
import json
import sys
from pathlib import Path
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

def unpack(result):
    assert not result.isError, "MCP returned error"
    if result.structuredContent is not None:
        return result.structuredContent
    assert len(result.content)==1
    return json.loads(result.content[0].text)

async def main():
    expected=json.loads(Path(sys.argv[1]).read_text())
    async with streamablehttp_client("http://127.0.0.1:8000/mcp") as (read,write,_):
        async with ClientSession(read,write) as session:
            await session.initialize()
            assert {t.name for t in (await session.list_tools()).tools}=={
                "get_scope","get_findings","get_azure_configuration"}
            scope=unpack(await session.call_tool("get_scope",{}))
            assert scope=={"scope":expected["scope"],"coverage":expected["coverage"]}
            azure=unpack(await session.call_tool("get_azure_configuration",{}))
            assert azure==expected["azure"]
            offset=0
            findings=[]
            for _ in range(1000):
                page=unpack(await session.call_tool("get_findings",{"offset":offset}))
                assert page["total"]==len(expected["findings"])
                findings.extend(page["items"])
                next_offset=page["next"]
                if next_offset is None:
                    break
                assert next_offset==offset+25
                offset=next_offset
            else:
                raise AssertionError("pagination limit reached")
            assert findings==expected["findings"]
            ids={f["id"] for f in findings}
            assert {"K05:fixture-missing-resources/app","K06:fixture-missing-resources/app"}<=ids
            assert not any("fixture-secure" in i for i in ids)
            print("Live Pod evidence retrieved through MCP; exact snapshot match")

if __name__=="__main__":
    asyncio.run(main())
