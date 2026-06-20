"""Group tools: list/get/create/delete/undelete groups and add/remove members."""

from ..models import GroupUser, flatten_users
from ._base import tool


def register(mcp, client) -> None:
    @tool(mcp, read_only=True)
    def get_groups() -> dict:
        """List all groups the current user belongs to, with members, balances, and simplified debts. (Non-group expenses live in group id 0.)"""
        return client.get("get_groups")

    @tool(mcp, read_only=True)
    def get_group(group_id: int) -> dict:
        """Get one group by id: members, per-member balances, original and simplified debts."""
        return client.get(f"get_group/{group_id}")

    @tool(mcp)
    def create_group(
        name: str,
        group_type: str | None = None,
        simplify_by_default: bool | None = None,
        users: list[GroupUser] | None = None,
    ) -> dict:
        """Create a group. group_type is one of home, trip, couple, other, apartment, house (prefer 'home'). Optionally add members (each GroupUser needs either user_id or first_name+last_name+email)."""
        body: dict = {"name": name}
        if group_type is not None:
            body["group_type"] = group_type
        if simplify_by_default is not None:
            body["simplify_by_default"] = simplify_by_default
        if users:
            body.update(flatten_users(users))
        return client.post("create_group", json=body)

    @tool(mcp, destructive=True)
    def delete_group(group_id: int) -> dict:
        """Delete a group and ALL its associated records (expenses, etc.). Returns {success}."""
        return client.post(f"delete_group/{group_id}")

    @tool(mcp)
    def undelete_group(group_id: int) -> dict:
        """Restore a previously deleted group. Returns {success}."""
        return client.post(f"undelete_group/{group_id}")

    @tool(mcp)
    def add_user_to_group(
        group_id: int,
        user_id: int | None = None,
        first_name: str | None = None,
        last_name: str | None = None,
        email: str | None = None,
    ) -> dict:
        """Add a user to a group. Provide EITHER user_id OR all of first_name+last_name+email (for someone not yet on Splitwise)."""
        body: dict = {"group_id": group_id}
        if user_id is not None:
            body["user_id"] = user_id
        else:
            if not (first_name and last_name and email):
                raise ValueError(
                    "provide either user_id, or all of first_name, last_name, email"
                )
            body.update(
                {"first_name": first_name, "last_name": last_name, "email": email}
            )
        return client.post("add_user_to_group", json=body)

    @tool(mcp, destructive=True)
    def remove_user_from_group(group_id: int, user_id: int) -> dict:
        """Remove a user from a group. Fails (success=false) if the user has a non-zero balance."""
        return client.post(
            "remove_user_from_group", json={"group_id": group_id, "user_id": user_id}
        )
