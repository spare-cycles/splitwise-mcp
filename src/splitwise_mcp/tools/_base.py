"""Shared helper for registering tools with optional, version-tolerant annotations.

FastMCP's support for the ``annotations=`` kwarg on ``@mcp.tool()`` has varied across SDK
versions. ``tool(...)`` tries to pass ``ToolAnnotations`` (read-only / destructive hints)
and silently falls back to a plain registration if the installed version rejects it, so a
version mismatch can never break startup.
"""

from __future__ import annotations

from typing import Callable

try:  # ToolAnnotations location is stable, but guard anyway.
    from mcp.types import ToolAnnotations
except Exception:  # pragma: no cover - defensive
    ToolAnnotations = None  # type: ignore[assignment]


def _build_annotations(read_only: bool, destructive: bool, idempotent: bool):
    if ToolAnnotations is None:
        return None
    kwargs: dict[str, bool] = {}
    if read_only:
        kwargs["readOnlyHint"] = True
    if destructive:
        kwargs["destructiveHint"] = True
    if idempotent:
        kwargs["idempotentHint"] = True
    if not kwargs:
        return None
    try:
        return ToolAnnotations(**kwargs)
    except Exception:  # pragma: no cover - defensive
        return None


def tool(
    mcp,
    *,
    read_only: bool = False,
    destructive: bool = False,
    idempotent: bool = False,
) -> Callable:
    """Return a decorator that registers a function as an MCP tool.

    Best-effort annotations: read-only for GETs, destructive for delete/remove tools.
    """
    annotations = _build_annotations(read_only, destructive, idempotent)

    def decorator(fn: Callable) -> Callable:
        if annotations is not None:
            try:
                return mcp.tool(annotations=annotations)(fn)
            except TypeError:
                pass
        return mcp.tool()(fn)

    return decorator
