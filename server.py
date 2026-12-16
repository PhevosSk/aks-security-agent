import json
from pathlib import Path
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("aks-evidence", host="0.0.0.0", port=8000,
              stateless_http=True, json_response=True)
DATA = json.loads(Path("/evidence/evidence.json").read_text())

@mcp.tool()
def get_scope() -> dict:
    return {"scope": DATA["scope"], "coverage": DATA["coverage"]}

@mcp.tool()
def get_findings(offset: int = 0) -> dict:
    if offset < 0:
        raise ValueError("invalid offset")
    rows = DATA["findings"]
    return {"items": rows[offset:offset+25],
            "next": offset+25 if offset+25 < len(rows) else None,
            "total": len(rows)}

@mcp.tool()
def get_azure_configuration() -> dict:
    return DATA["azure"]

if __name__ == "__main__":
    mcp.run(transport="streamable-http")
