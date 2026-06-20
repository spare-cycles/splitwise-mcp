"""Tests for SplitwiseClient: response handling, transport errors, lazy auth."""

import httpx
import pytest
import respx

from splitwise_mcp.client import SplitwiseClient, SplitwiseError, _drop_none, _format_errors

BASE = "https://secure.splitwise.com/api/v3.0"


def make_client() -> SplitwiseClient:
    return SplitwiseClient(api_key="test-key")


@respx.mock
def test_get_success_returns_body():
    respx.get(f"{BASE}/get_current_user").mock(
        return_value=httpx.Response(200, json={"user": {"id": 1}})
    )
    assert make_client().get("get_current_user") == {"user": {"id": 1}}


@respx.mock
def test_http_error_raises():
    respx.get(f"{BASE}/get_user/999").mock(return_value=httpx.Response(404, json={}))
    with pytest.raises(SplitwiseError):
        make_client().get("get_user/999")


@respx.mock
def test_success_false_raises_with_detail():
    respx.post(f"{BASE}/remove_user_from_group").mock(
        return_value=httpx.Response(
            200,
            json={"success": False, "errors": {"base": ["The user has a non-zero balance"]}},
        )
    )
    with pytest.raises(SplitwiseError) as exc:
        make_client().post("remove_user_from_group", json={"group_id": 1, "user_id": 2})
    assert "non-zero balance" in str(exc.value)


@respx.mock
def test_errors_only_raises_by_default():
    # create_expense / update_expense have no `success` field: success means empty errors.
    respx.post(f"{BASE}/create_expense").mock(
        return_value=httpx.Response(200, json={"expenses": [], "errors": {"base": ["bad"]}})
    )
    with pytest.raises(SplitwiseError):
        make_client().post("create_expense", json={})


@respx.mock
def test_empty_errors_object_returns():
    respx.post(f"{BASE}/create_expense").mock(
        return_value=httpx.Response(200, json={"expenses": [{"id": 9}], "errors": {}})
    )
    result = make_client().post("create_expense", json={})
    assert result["expenses"][0]["id"] == 9


@respx.mock
def test_create_friends_partial_success_does_not_raise():
    body = {"users": [{"id": 5}], "errors": {"users__1__email": ["Invalid email"]}}
    respx.post(f"{BASE}/create_friends").mock(return_value=httpx.Response(200, json=body))
    result = make_client().post("create_friends", json={}, raise_on_errors=False)
    assert result == body  # successful user preserved alongside the error


@respx.mock
def test_transport_error_mapped_to_splitwise_error():
    respx.get(f"{BASE}/get_current_user").mock(side_effect=httpx.ConnectError("boom"))
    with pytest.raises(SplitwiseError) as exc:
        make_client().get("get_current_user")
    assert "network error" in str(exc.value)


@respx.mock
def test_get_drops_none_params_but_keeps_zero():
    route = respx.get(f"{BASE}/get_expenses").mock(
        return_value=httpx.Response(200, json={"expenses": []})
    )
    make_client().get(
        "get_expenses", params={"group_id": None, "limit": 20, "offset": 0}
    )
    params = route.calls.last.request.url.params
    assert "group_id" not in params
    assert params["limit"] == "20"
    assert params["offset"] == "0"  # zero is a real value, must be sent


def test_missing_key_raises_runtimeerror(monkeypatch):
    monkeypatch.delenv("SPLITWISE_API_KEY", raising=False)
    with pytest.raises(RuntimeError):
        SplitwiseClient().get("get_current_user")


def test_lazy_key_from_env(monkeypatch):
    monkeypatch.setenv("SPLITWISE_API_KEY", "env-key")
    client = SplitwiseClient()
    assert client._auth_header() == {"Authorization": "Bearer env-key"}


def test_drop_none_helper():
    assert _drop_none({"a": 1, "b": None, "c": 0}) == {"a": 1, "c": 0}
    assert _drop_none(None) is None


def test_format_errors_shapes():
    assert "non-zero" in _format_errors({"base": ["non-zero balance"]})
    assert _format_errors(["a", "b"]) == "a; b"
    assert _format_errors({}) == ""
