"""Tests for the models, flatten_users, and tool registration."""

import anyio
import pytest
from mcp.server.fastmcp import FastMCP
from pydantic import ValidationError

from splitwise_mcp.client import SplitwiseClient
from splitwise_mcp.models import (
    ExpenseUserShare,
    FriendInput,
    GroupUser,
    flatten_users,
)
from splitwise_mcp.tools import register_all

EXPECTED_TOOLS = {
    # users
    "get_current_user", "get_user", "update_user",
    # groups
    "get_groups", "get_group", "create_group", "delete_group", "undelete_group",
    "add_user_to_group", "remove_user_from_group",
    # friends
    "get_friends", "get_friend", "create_friend", "create_friends", "delete_friend",
    # expenses
    "get_expenses", "get_expense", "create_expense", "update_expense",
    "delete_expense", "undelete_expense",
    # comments
    "get_comments", "create_comment", "delete_comment",
    # misc
    "get_notifications", "get_currencies", "get_categories",
}


def test_registers_all_27_tools():
    mcp = FastMCP("test")
    register_all(mcp, SplitwiseClient(api_key="x"))
    tools = anyio.run(mcp.list_tools)
    names = {t.name for t in tools}
    assert len(tools) == 27
    assert names == EXPECTED_TOOLS


def test_flatten_expense_shares():
    users = [
        ExpenseUserShare(user_id=1, paid_share="10.00", owed_share="5.00"),
        ExpenseUserShare(
            email="a@b.com", first_name="A", last_name="B",
            paid_share="0.00", owed_share="5.00",
        ),
    ]
    flat = flatten_users(users)
    assert flat["users__0__user_id"] == 1
    assert flat["users__0__paid_share"] == "10.00"
    assert "users__0__email" not in flat  # None fields excluded
    assert flat["users__1__email"] == "a@b.com"
    assert "users__1__user_id" not in flat  # never emits absent identity


def test_flatten_friends_never_emits_user_id():
    flat = flatten_users([FriendInput(email="x@y.com", first_name="X", last_name="Y")])
    assert flat == {
        "users__0__email": "x@y.com",
        "users__0__first_name": "X",
        "users__0__last_name": "Y",
    }


def test_expense_share_identity_xor():
    with pytest.raises(ValidationError):  # neither identity
        ExpenseUserShare(paid_share="1", owed_share="1")
    with pytest.raises(ValidationError):  # both identities
        ExpenseUserShare(
            user_id=1, email="a@b.com", first_name="A", last_name="B",
            paid_share="1", owed_share="1",
        )
    # valid: user_id only
    ExpenseUserShare(user_id=1, paid_share="1", owed_share="1")


def test_group_user_identity_xor():
    with pytest.raises(ValidationError):
        GroupUser()  # neither
    GroupUser(user_id=7)  # valid
    GroupUser(first_name="A", last_name="B", email="a@b.com")  # valid


def test_friend_requires_email():
    with pytest.raises(ValidationError):
        FriendInput(first_name="A")  # type: ignore[call-arg]
    FriendInput(email="a@b.com")  # valid
