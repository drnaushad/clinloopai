"""Local aggregate-only stdio server for the synthetic research checkout."""

from importlib.metadata import version

if version("mcp").split(".")[0] == "1":
    from mcp.server.fastmcp import FastMCP as Server
else:
    from mcp.server.mcpserver import MCPServer as Server
from publication.gate import verify

server = Server("clinloop-evidence")


@server.tool()
def synthetic_evidence() -> dict:
    """Return hash-checked synthetic study counts only. No clinical authorization."""
    return verify()


@server.tool()
def release_status() -> dict:
    """Report unmet human gates. This tool cannot grant approval."""
    verify()
    return dict(
        enrollment=False,
        clinical_use=False,
        external_validation=False,
        pending=[
            "independent bilingual references",
            "site authorization",
            "silent pilot",
            "clinical utility study",
        ],
    )


if __name__ == "__main__":
    server.run(transport="stdio")
