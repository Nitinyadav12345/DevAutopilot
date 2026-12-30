import base64
import hashlib
import json
from collections.abc import Iterator
from unittest.mock import MagicMock, patch
from urllib.parse import parse_qs, urlsplit

import pytest
from django.core.cache import cache
from django.test import Client, override_settings
from redis.exceptions import RedisError

from users.models import User

pytestmark = pytest.mark.django_db
START = "/api/v1/auth/github/start"
CALLBACK = "/api/v1/auth/github/callback"
ME = "/api/v1/auth/me"
LOGOUT = "/api/v1/auth/logout"
ORIGIN = "https://ui.example.test"


@pytest.fixture(autouse=True)
def provider() -> Iterator[MagicMock]:
    with (
        override_settings(
            GITHUB_OAUTH_CLIENT_ID="test-app",
            GITHUB_OAUTH_CLIENT_SECRET="test-only",
            FRONTEND_URL=ORIGIN,
        ),
        patch("integrations.github_oauth.HTTPSConnection") as mock,
    ):
        yield mock


def reply(data: object, status: int = 200) -> MagicMock:
    response = MagicMock(status=status)
    response.read.return_value = json.dumps(data).encode()
    return response


def start(client: Client) -> dict[str, str]:
    response = client.get(START)
    assert response.status_code == 302
    assert "no-store" in response["Cache-Control"]
    url = urlsplit(response["Location"])
    assert (url.scheme, url.netloc, url.path) == (
        "https",
        "github.com",
        "/login/oauth/authorize",
    )
    return {
        key: values[0]
        for key, values in parse_qs(url.query, keep_blank_values=True).items()
    }


def grant(provider: MagicMock, login: str = "octo") -> None:
    provider.return_value.getresponse.side_effect = [
        reply({"access_token": "ephemeral-test-token"}),
        reply({"login": login, "id": 123, "email": "private@example.test"}),
    ]


def test_login_session_and_csrf_logout(provider: MagicMock) -> None:
    client = Client(enforce_csrf_checks=True)
    query = start(client)
    old_session = client.session.session_key
    assert query["client_id"] == "test-app"
    assert query["scope"] == ""
    assert query["redirect_uri"] == ORIGIN + CALLBACK
    assert query["code_challenge_method"] == "S256"
    assert len(query["state"]) >= 43
    grant(provider)
    response = client.get(
        CALLBACK,
        {"state": query["state"], "code": "once", "next": "https://other.example"},
    )
    assert response.status_code == 302
    assert response["Location"] == ORIGIN + "/dashboard"
    assert response["Referrer-Policy"] == "no-referrer"
    assert response.cookies["sessionid"]["httponly"]
    assert client.session.session_key != old_session
    assert "ephemeral-test-token" not in str(dict(client.session))
    assert [c.args[0] for c in provider.call_args_list] == [
        "github.com",
        "api.github.com",
    ]
    exchange, profile = provider.return_value.request.call_args_list
    assert exchange.args == ("POST", "/login/oauth/access_token")
    form = parse_qs(exchange.kwargs["body"])
    assert form["code"] == ["once"]
    assert form["redirect_uri"] == [ORIGIN + CALLBACK]
    digest = hashlib.sha256(form["code_verifier"][0].encode()).digest()
    assert (
        base64.urlsafe_b64encode(digest).decode().rstrip("=") == query["code_challenge"]
    )
    assert profile.args == ("GET", "/user")
    assert profile.kwargs["headers"]["Authorization"] == "Bearer ephemeral-test-token"
    user = User.objects.get()
    assert not user.has_usable_password()
    assert user.email is None
    me = client.get(ME)
    assert me.json() == {
        "user": {"id": str(user.pk), "username": "octo", "github_user_id": 123},
        "workspaces": [],
    }
    assert "no-store" in me["Cache-Control"]
    assert client.post(LOGOUT).status_code == 403
    assert client.get(LOGOUT).status_code == 405
    assert (
        client.post(
            LOGOUT, HTTP_X_CSRFTOKEN=client.cookies["csrftoken"].value
        ).status_code
        == 204
    )
    assert client.get(ME).status_code == 401
    assert client.post(LOGOUT).status_code == 401


def test_invalid_session_and_replay(client: Client, provider: MagicMock) -> None:
    previous = start(client)["state"]
    state = start(client)["state"]
    assert previous != state
    params = {"code": "once", "state": state}
    assert Client().get(CALLBACK, params).status_code == 400
    for wrong in ("", previous, "invalid"):
        assert client.get(CALLBACK, {**params, "state": wrong}).status_code == 400
    provider.assert_not_called()
    grant(provider)
    assert client.get(CALLBACK, params).status_code == 302
    assert client.get(CALLBACK, params).status_code == 400
    assert provider.call_count == 2


def test_expired_state(client: Client, provider: MagicMock) -> None:
    state = start(client)["state"]
    cache.delete(f"oauth:{state}")
    assert client.get(CALLBACK, {"code": "once", "state": state}).status_code == 400
    provider.assert_not_called()


def test_denial_consumes_state(client: Client, provider: MagicMock) -> None:
    state = start(client)["state"]
    result = client.get(
        CALLBACK,
        {"state": state, "error": "access_denied", "code": "ignored"},
        HTTP_SEC_FETCH_MODE="navigate",
    )
    assert result["Location"] == ORIGIN + "/login?error=rejected"
    assert client.get(CALLBACK, {"state": state, "code": "once"}).status_code == 400
    provider.assert_not_called()


def test_unconfigured_and_unavailable(client: Client, provider: MagicMock) -> None:
    with override_settings(GITHUB_OAUTH_CLIENT_SECRET=""):
        assert client.get(START).status_code == 503
        assert (
            client.get(START, HTTP_SEC_FETCH_MODE="navigate")["Location"]
            == ORIGIN + "/login?error=unavailable"
        )
    with patch("users.services.cache.set", side_effect=RedisError):
        assert client.get(START).status_code == 503
    provider.assert_not_called()


@pytest.mark.parametrize(
    ("responses", "status"),
    [
        ([TimeoutError("private detail")], 503),
        ([reply({"error": "bad_verification_code"})], 400),
        ([reply({"error": "incorrect_client_credentials"})], 503),
        ([reply({}, 302)], 503),
        ([reply({"access_token": "test"}), reply({"id": True, "login": "name"})], 503),
        ([reply({"access_token": "test"}), reply({"id": 123, "login": ""})], 503),
    ],
)
def test_safe_failure(
    client: Client, provider: MagicMock, responses: list[object], status: int
) -> None:
    state = start(client)["state"]
    provider.return_value.getresponse.side_effect = responses
    params = {"state": state, "code": "temporary-grant"}
    result = client.get(CALLBACK, params)
    assert result.status_code == status
    assert result.json()["error"]["request_id"]
    for secret in (b"private detail", b"test-only", b"temporary-grant", state.encode()):
        assert secret not in result.content
    assert client.get(CALLBACK, params).status_code == 400
    assert not User.objects.exists()
    assert client.get(ME).status_code == 401


def test_recycled_handle_and_rename(client: Client, provider: MagicMock) -> None:
    other = User.objects.create_user(username="octo", github_user_id=456)
    for name in ("octo", "renamed"):
        grant(provider, name)
        state = start(client)["state"]
        assert (
            client.get(CALLBACK, {"code": "valid", "state": state}).status_code == 302
        )
        user = User.objects.get(github_user_id=123)
        assert user != other
        assert client.get(ME).json()["user"]["id"] == str(user.pk)
        client.logout()
    assert User.objects.count() == 2


def test_inactive_account(client: Client, provider: MagicMock) -> None:
    User.objects.create_user(username="inactive", github_user_id=123, is_active=False)
    grant(provider)
    state = start(client)["state"]
    assert client.get(CALLBACK, {"code": "once", "state": state}).status_code == 400
    assert client.get(ME).status_code == 401
