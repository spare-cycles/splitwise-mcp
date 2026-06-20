"""User tools: get_current_user, get_user, update_user."""

from ._base import tool


def register(mcp, client) -> None:
    @tool(mcp, read_only=True)
    def get_current_user() -> dict:
        """Get the authenticated Splitwise user: id, name, email, default_currency, locale, and notification settings."""
        return client.get("get_current_user")

    @tool(mcp, read_only=True)
    def get_user(user_id: int) -> dict:
        """Get a user's public profile (id, name, email, picture) by their Splitwise user id."""
        return client.get(f"get_user/{user_id}")

    @tool(mcp)
    def update_user(
        user_id: int,
        first_name: str | None = None,
        last_name: str | None = None,
        email: str | None = None,
        password: str | None = None,
        locale: str | None = None,
        default_currency: str | None = None,
    ) -> dict:
        """Update a user. Only the fields you pass are changed. With API-key auth you can only update your own account."""
        body = {
            k: v
            for k, v in {
                "first_name": first_name,
                "last_name": last_name,
                "email": email,
                "password": password,
                "locale": locale,
                "default_currency": default_currency,
            }.items()
            if v is not None
        }
        return client.post(f"update_user/{user_id}", json=body)
