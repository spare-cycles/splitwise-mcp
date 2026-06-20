"""Comment tools: list/create/delete comments on an expense."""

from ._base import tool


def register(mcp, client) -> None:
    @tool(mcp, read_only=True)
    def get_comments(expense_id: int) -> dict:
        """List all comments on a given expense."""
        return client.get("get_comments", params={"expense_id": expense_id})

    @tool(mcp)
    def create_comment(expense_id: int, content: str) -> dict:
        """Add a comment to an expense. Returns the created comment."""
        return client.post(
            "create_comment", json={"expense_id": expense_id, "content": content}
        )

    @tool(mcp, destructive=True)
    def delete_comment(comment_id: int) -> dict:
        """Delete a comment by id. Returns the deleted comment."""
        return client.post(f"delete_comment/{comment_id}")
