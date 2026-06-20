"""Friend tools: list/get/create (single & bulk)/delete friends."""

from ..models import FriendInput, flatten_users
from ._base import tool


def register(mcp, client) -> None:
    @tool(mcp, read_only=True)
    def get_friends() -> dict:
        """List the current user's friends with overall and per-group balances."""
        return client.get("get_friends")

    @tool(mcp, read_only=True)
    def get_friend(friend_id: int) -> dict:
        """Get one friend by their user id, including balances with the current user."""
        return client.get(f"get_friend/{friend_id}")

    @tool(mcp)
    def create_friend(
        user_email: str,
        user_first_name: str | None = None,
        user_last_name: str | None = None,
    ) -> dict:
        """Add a single friend by email. first/last name are used only if the user doesn't already exist."""
        body: dict = {"user_email": user_email}
        if user_first_name is not None:
            body["user_first_name"] = user_first_name
        if user_last_name is not None:
            body["user_last_name"] = user_last_name
        return client.post("create_friend", json=body)

    @tool(mcp)
    def create_friends(users: list[FriendInput]) -> dict:
        """Add multiple friends at once. Each FriendInput needs an email (first/last name used only for new users). Returns {users, errors}; partial success is possible, so inspect both."""
        return client.post(
            "create_friends", json=flatten_users(users), raise_on_errors=False
        )

    @tool(mcp, destructive=True)
    def delete_friend(friend_id: int) -> dict:
        """End the friendship with the given user id. Returns {success}."""
        return client.post(f"delete_friend/{friend_id}")
