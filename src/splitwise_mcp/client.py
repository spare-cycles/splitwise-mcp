"""HTTP client for the Splitwise API v3.0.

Wraps ``httpx`` and centralizes the two things that make this API awkward:

1. **Auth** — a personal API key sent as ``Authorization: Bearer <key>``. The key is
   read lazily on the first request so importing the module and registering tools never
   requires a key (only an actual API call does).
2. **"200 but failed"** — several write endpoints return HTTP 200 even on failure. Success
   must be read from a ``success: false`` flag or a non-empty ``errors`` object in the body.
   ``_handle`` normalizes all of this into either a parsed ``dict`` or a ``SplitwiseError``.
"""

from __future__ import annotations

import os
from typing import Any

import httpx

BASE_URL = "https://secure.splitwise.com/api/v3.0"
API_KEY_ENV = "SPLITWISE_API_KEY"


class SplitwiseError(Exception):
    """Raised for any Splitwise API failure.

    Covers HTTP >= 400, in-body ``success: false`` / non-empty ``errors`` responses, and
    transport-level failures (timeout / connection / read errors) that would otherwise leak
    raw ``httpx`` exceptions to the MCP client.
    """


def _format_errors(errors: Any) -> str:
    """Render Splitwise's ``errors`` (dict-of-lists or list-of-strings) as one string."""
    if not errors:
        return ""
    if isinstance(errors, dict):
        parts = []
        for field, messages in errors.items():
            if isinstance(messages, (list, tuple)):
                parts.append(f"{field}: {'; '.join(str(m) for m in messages)}")
            else:
                parts.append(f"{field}: {messages}")
        return " | ".join(parts)
    if isinstance(errors, (list, tuple)):
        return "; ".join(str(m) for m in errors)
    return str(errors)


class SplitwiseClient:
    """Thin synchronous wrapper around the Splitwise REST API.

    A single instance is created at import time and shared across all tools. FastMCP
    dispatches synchronous tool functions to a worker threadpool, so the underlying
    ``httpx.Client`` is used concurrently; ``httpx.Client`` is documented as thread-safe for
    this, so the shared-client design is intentional.
    """

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str = BASE_URL,
        timeout: float = 10.0,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        # Explicit key wins; otherwise resolved lazily from the environment on first use.
        self._api_key: str | None = api_key
        self._client = httpx.Client(
            base_url=self._base_url,
            timeout=httpx.Timeout(timeout),
            limits=httpx.Limits(max_connections=10, max_keepalive_connections=5),
        )

    # -- auth ---------------------------------------------------------------------------

    def _auth_header(self) -> dict[str, str]:
        """Resolve the API key lazily and build the Authorization header.

        Raises ``RuntimeError`` (not ``SplitwiseError``) if no key is configured — this is a
        setup problem, surfaced clearly the first time a tool actually calls the API.
        """
        if self._api_key is None:
            self._api_key = os.environ.get(API_KEY_ENV)
        if not self._api_key:
            raise RuntimeError(
                f"{API_KEY_ENV} is not set. Generate a personal API key at "
                "https://secure.splitwise.com/apps and set it in the environment "
                "(or a .env file) before calling Splitwise tools."
            )
        return {"Authorization": f"Bearer {self._api_key}"}

    # -- requests -----------------------------------------------------------------------

    def get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """GET ``path`` with ``params`` (None values dropped)."""
        return self._request("GET", path, params=_drop_none(params))

    def post(
        self,
        path: str,
        json: dict[str, Any] | None = None,
        raise_on_errors: bool = True,
    ) -> dict[str, Any]:
        """POST ``json`` to ``path``.

        ``raise_on_errors=False`` is used for endpoints that allow partial success
        (``create_friends``), so the raw ``{users, errors}`` body is returned instead of
        raising when some items fail.
        """
        return self._request("POST", path, json=json, raise_on_errors=raise_on_errors)

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
        raise_on_errors: bool = True,
    ) -> dict[str, Any]:
        # Build the absolute URL explicitly rather than relying on httpx base_url joining,
        # which strips/merges leading slashes in surprising ways.
        url = f"{self._base_url}/{path.lstrip('/')}"
        try:
            response = self._client.request(
                method,
                url,
                params=params,
                json=json,
                headers=self._auth_header(),
            )
        except httpx.HTTPError as exc:  # timeout, connect, read, etc.
            raise SplitwiseError(f"network error calling {method} {path}: {exc}") from exc
        return self._handle(response, raise_on_errors=raise_on_errors)

    # -- response handling --------------------------------------------------------------

    @staticmethod
    def _handle(response: httpx.Response, raise_on_errors: bool = True) -> dict[str, Any]:
        """Turn an httpx response into a dict, or raise ``SplitwiseError``.

        Rules (the success signal is not uniform across Splitwise endpoints):
          1. HTTP >= 400 -> raise (covers create_group 400s, GET 401/403/404, 429, 5xx).
          2. body has ``success`` key and it is False -> raise (delete/undelete/add/remove).
          3. ``raise_on_errors`` and non-empty ``errors`` with no ``success`` key -> raise
             (the all-or-nothing create_expense / update_expense case).
          4. otherwise return the parsed dict.
        """
        if response.status_code >= 400:
            raise SplitwiseError(
                f"HTTP {response.status_code} from Splitwise: {response.text}"
            )

        try:
            data = response.json()
        except ValueError as exc:
            raise SplitwiseError(
                f"Splitwise returned non-JSON response: {response.text!r}"
            ) from exc

        if not isinstance(data, dict):
            return {"result": data}

        if data.get("success") is False:
            detail = _format_errors(data.get("errors")) or "operation was not successful"
            raise SplitwiseError(f"Splitwise operation failed: {detail}")

        if raise_on_errors and "success" not in data and data.get("errors"):
            raise SplitwiseError(
                f"Splitwise operation failed: {_format_errors(data['errors'])}"
            )

        return data


def _drop_none(d: dict[str, Any] | None) -> dict[str, Any] | None:
    """Remove keys whose value is ``None`` so optional filters aren't sent as empty params."""
    if not d:
        return d
    return {k: v for k, v in d.items() if v is not None}
