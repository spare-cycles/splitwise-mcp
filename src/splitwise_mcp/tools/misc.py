"""Misc tools: notifications, currencies, categories."""

from ._base import tool


def register(mcp, client) -> None:
    @tool(mcp, read_only=True)
    def get_notifications(
        updated_after: str | None = None,
        limit: int | None = None,
    ) -> dict:
        """Get recent activity on the account, most recent first. updated_after is ISO-8601; limit defaults to 0 = the maximum the server allows."""
        return client.get(
            "get_notifications",
            params={"updated_after": updated_after, "limit": limit},
        )

    @tool(mcp, read_only=True)
    def get_currencies() -> dict:
        """List every currency code Splitwise supports (mostly ISO 4217)."""
        return client.get("get_currencies")

    @tool(mcp, read_only=True)
    def get_categories() -> dict:
        """List expense categories and their subcategories. When creating an expense, use a SUBcategory id."""
        return client.get("get_categories")
