"""Structured inputs for the tools that take a list of users.

Splitwise expects user lists as *flattened* params: ``users__0__user_id``,
``users__0__paid_share``, etc. These models let the MCP client pass clean nested objects;
``flatten_users`` converts a list of them into the flattened wire format.

Each model only declares the fields its endpoint accepts, so a model can never emit a key
its endpoint doesn't understand (e.g. ``FriendInput`` has no ``user_id`` or share fields).
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, model_validator


def _has_full_name_identity(values: "BaseModel") -> bool:
    return all(
        getattr(values, f, None) is not None
        for f in ("email", "first_name", "last_name")
    )


class ExpenseUserShare(BaseModel):
    """One participant's share of an expense.

    Identify the user by **either** ``user_id`` **or** all of
    ``email`` + ``first_name`` + ``last_name`` (for someone not yet on Splitwise).
    ``paid_share`` and ``owed_share`` are decimal strings with 2 places, e.g. ``"12.50"``.
    Across all participants, paid shares must sum to the cost and owed shares must too.
    """

    user_id: int | None = None
    email: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    paid_share: str
    owed_share: str

    @model_validator(mode="after")
    def _check_identity(self) -> "ExpenseUserShare":
        if (self.user_id is not None) == _has_full_name_identity(self):
            raise ValueError(
                "provide exactly one of: user_id, or all of "
                "(email, first_name, last_name)"
            )
        return self


class GroupUser(BaseModel):
    """A member to add when creating a group.

    Identify by **either** ``user_id`` **or** all of ``first_name`` + ``last_name`` +
    ``email``.
    """

    user_id: int | None = None
    first_name: str | None = None
    last_name: str | None = None
    email: str | None = None

    @model_validator(mode="after")
    def _check_identity(self) -> "GroupUser":
        if (self.user_id is not None) == _has_full_name_identity(self):
            raise ValueError(
                "provide exactly one of: user_id, or all of "
                "(first_name, last_name, email)"
            )
        return self


class FriendInput(BaseModel):
    """A friend to add in a bulk ``create_friends`` call.

    ``email`` is always required. ``first_name``/``last_name`` are required by Splitwise
    only when the person isn't already a registered user; supply them to be safe.
    """

    email: str
    first_name: str | None = None
    last_name: str | None = None


def flatten_users(users: list[Any]) -> dict[str, Any]:
    """Flatten a list of user models into ``users__{i}__{field}`` params.

    Emits one key per **non-None** field of each item, preserving list order. Accepts
    Pydantic models (``model_dump``) or plain dicts. Performs no field-set validation —
    that is each model's responsibility.
    """
    flat: dict[str, Any] = {}
    for i, user in enumerate(users):
        if isinstance(user, BaseModel):
            fields = user.model_dump(exclude_none=True)
        else:
            fields = {k: v for k, v in dict(user).items() if v is not None}
        for key, value in fields.items():
            flat[f"users__{i}__{key}"] = value
    return flat
