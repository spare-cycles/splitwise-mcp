"""FastMCP server exposing the full Splitwise API v3.0.

Run over stdio (the default transport) for Claude Desktop / Claude Code:

    splitwise-mcp            # via the installed console script
    uv run splitwise-mcp     # from a checkout

The Splitwise API key is read lazily on the first API call, so the server starts and all
tools register even when ``SPLITWISE_API_KEY`` is unset.
"""

from __future__ import annotations

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

from .client import SplitwiseClient
from .tools import register_all

# Load .env for local development (no-op if absent). Never overrides real env vars.
load_dotenv()

mcp = FastMCP("splitwise")
client = SplitwiseClient()  # no key read here — validated lazily on first request
register_all(mcp, client)  # registers all 27 tools; requires no API key


def main() -> None:
    """Console-script entry point: serve over stdio."""
    mcp.run()


if __name__ == "__main__":
    main()
