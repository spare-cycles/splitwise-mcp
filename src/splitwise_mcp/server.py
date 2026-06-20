"""FastMCP server exposing the full Splitwise API v3.0.

Run over stdio (the default transport) for Claude Desktop / Claude Code:

    splitwise-mcp            # via the installed console script
    uv run splitwise-mcp     # from a checkout

Or self-host over HTTP (e.g. behind a reverse proxy / Cloudflare Access) by setting
``SPLITWISE_MCP_TRANSPORT=streamable-http`` (or ``sse``); bind with the standard
``FASTMCP_HOST`` / ``FASTMCP_PORT`` env vars. In HTTP mode the key is supplied to the
server's own environment rather than by the MCP client.

The Splitwise API key is read lazily on the first API call, so the server starts and all
tools register even when ``SPLITWISE_API_KEY`` is unset.
"""

from __future__ import annotations

import os

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import PlainTextResponse

from .client import SplitwiseClient
from .tools import register_all

# Load .env for local development (no-op if absent). Never overrides real env vars.
load_dotenv()

# Host/port must be passed to the constructor — this FastMCP version does NOT read the
# FASTMCP_HOST / FASTMCP_PORT env vars on its own. Defaults match FastMCP's (stdio ignores them).
mcp = FastMCP(
    "splitwise",
    host=os.environ.get("FASTMCP_HOST", "127.0.0.1"),
    port=int(os.environ.get("FASTMCP_PORT", "8000")),
)
client = SplitwiseClient()  # no key read here — validated lazily on first request
register_all(mcp, client)  # registers all 27 tools; requires no API key


@mcp.custom_route("/healthz", methods=["GET"])
async def healthz(_request: Request) -> PlainTextResponse:
    """Liveness probe for HTTP/self-hosted mode — plain GET 200 (only mounted in HTTP transports)."""
    return PlainTextResponse("ok")


def main() -> None:
    """Console-script entry point.

    Serves over stdio by default. Set ``SPLITWISE_MCP_TRANSPORT`` to ``streamable-http``
    or ``sse`` to self-host over HTTP behind a reverse proxy (bind via ``FASTMCP_HOST`` /
    ``FASTMCP_PORT``).
    """
    transport = os.environ.get("SPLITWISE_MCP_TRANSPORT")
    if transport:
        valid = {"stdio", "sse", "streamable-http"}
        if transport not in valid:
            raise SystemExit(
                f"SPLITWISE_MCP_TRANSPORT must be one of {sorted(valid)}, got {transport!r}"
            )
        mcp.run(transport=transport)  # type: ignore[arg-type]
    else:
        mcp.run()


if __name__ == "__main__":
    main()
