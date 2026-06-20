"""Tool registration. Each domain module exposes ``register(mcp, client)``."""

from . import comments, expenses, friends, groups, misc, users

_MODULES = (users, groups, friends, expenses, comments, misc)


def register_all(mcp, client) -> None:
    """Register all 27 Splitwise tools on the given FastMCP instance."""
    for module in _MODULES:
        module.register(mcp, client)
