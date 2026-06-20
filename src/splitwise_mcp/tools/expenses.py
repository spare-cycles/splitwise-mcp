"""Expense tools: list/get/create/update/delete/undelete expenses."""

from ..models import ExpenseUserShare, flatten_users
from ._base import tool


def register(mcp, client) -> None:
    @tool(mcp, read_only=True)
    def get_expenses(
        group_id: int | None = None,
        friend_id: int | None = None,
        dated_after: str | None = None,
        dated_before: str | None = None,
        updated_after: str | None = None,
        updated_before: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> dict:
        """List the current user's expenses. Filter by group_id or friend_id and by ISO-8601 date/updated bounds. limit defaults to 20, offset to 0 (use 0 limit for as many as allowed)."""
        params = {
            "group_id": group_id,
            "friend_id": friend_id,
            "dated_after": dated_after,
            "dated_before": dated_before,
            "updated_after": updated_after,
            "updated_before": updated_before,
            "limit": limit,
            "offset": offset,
        }
        return client.get("get_expenses", params=params)

    @tool(mcp, read_only=True)
    def get_expense(expense_id: int) -> dict:
        """Get one expense by id: cost, shares, repayments, comments, and receipt URLs."""
        return client.get(f"get_expense/{expense_id}")

    @tool(mcp)
    def create_expense(
        cost: str,
        description: str,
        group_id: int = 0,
        split_equally: bool = False,
        users: list[ExpenseUserShare] | None = None,
        details: str | None = None,
        date: str | None = None,
        currency_code: str | None = None,
        category_id: int | None = None,
        repeat_interval: str | None = None,
    ) -> dict:
        """Create an expense. cost is a decimal string like "25.00".
        Two modes:
          - Equal split: set split_equally=True with a real group_id (the current user pays).
          - By shares: pass `users` (list of ExpenseUserShare); paid_shares must sum to cost and owed_shares must sum to cost. group_id may be 0 for a non-group expense.
        repeat_interval is one of never, weekly, fortnightly, monthly, yearly. category_id must be a SUBcategory id from get_categories."""
        body: dict = {"cost": cost, "description": description, "group_id": group_id}
        for key, value in {
            "details": details,
            "date": date,
            "currency_code": currency_code,
            "category_id": category_id,
            "repeat_interval": repeat_interval,
        }.items():
            if value is not None:
                body[key] = value

        if split_equally:
            if not group_id:
                raise ValueError("split_equally requires a real group_id (not 0)")
            body["split_equally"] = True
        elif users:
            body.update(flatten_users(users))
        else:
            raise ValueError(
                "provide either split_equally=True (with a group_id) or a non-empty users list"
            )
        return client.post("create_expense", json=body)

    @tool(mcp)
    def update_expense(
        expense_id: int,
        cost: str | None = None,
        description: str | None = None,
        group_id: int | None = None,
        users: list[ExpenseUserShare] | None = None,
        details: str | None = None,
        date: str | None = None,
        currency_code: str | None = None,
        category_id: int | None = None,
        repeat_interval: str | None = None,
    ) -> dict:
        """Update an expense; only the fields you pass change. IMPORTANT: to change cost or any share you must pass the COMPLETE `users` list — supplying any share overwrites ALL shares for the expense."""
        body: dict = {}
        for key, value in {
            "cost": cost,
            "description": description,
            "group_id": group_id,
            "details": details,
            "date": date,
            "currency_code": currency_code,
            "category_id": category_id,
            "repeat_interval": repeat_interval,
        }.items():
            if value is not None:
                body[key] = value
        if users:
            body.update(flatten_users(users))
        return client.post(f"update_expense/{expense_id}", json=body)

    @tool(mcp, destructive=True)
    def delete_expense(expense_id: int) -> dict:
        """Delete an expense by id. Returns {success}."""
        return client.post(f"delete_expense/{expense_id}")

    @tool(mcp)
    def undelete_expense(expense_id: int) -> dict:
        """Restore a previously deleted expense by id. Returns {success}."""
        return client.post(f"undelete_expense/{expense_id}")
