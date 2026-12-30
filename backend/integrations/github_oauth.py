"""GitHub OAuth App web flow. Tokens live only for the identity request."""

import base64
import hashlib
import json
import re
from dataclasses import dataclass
from http.client import HTTPException, HTTPSConnection
from urllib.parse import urlencode

from django.conf import settings
from django.urls import reverse


class LoginRejected(Exception):
    """The grant was declined or invalid."""


class ProviderUnavailable(Exception):
    """The provider is unconfigured, unreachable or returned unexpected data."""


@dataclass(frozen=True)
class Identity:
    id: int
    login: str


def _callback() -> str:
    if not settings.GITHUB_OAUTH_CLIENT_ID or not settings.GITHUB_OAUTH_CLIENT_SECRET:
        raise ProviderUnavailable
    return settings.FRONTEND_URL + reverse("github-callback")


def authorization_url(state: str, verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    query = urlencode(
        {
            "client_id": settings.GITHUB_OAUTH_CLIENT_ID,
            "redirect_uri": _callback(),
            "state": state,
            "scope": "",
            "code_challenge": base64.urlsafe_b64encode(digest).rstrip(b"="),
            "code_challenge_method": "S256",
        }
    )
    return f"https://github.com/login/oauth/authorize?{query}"


def _request(
    host: str,
    path: str,
    *,
    form: dict[str, str] | None = None,
    token: str | None = None,
) -> dict[str, object]:
    headers = {"Accept": "application/json", "User-Agent": "DevAutopilot"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if form:
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    # A single HTTPS request per step. Never follow redirects with credentials.
    connection = HTTPSConnection(host, timeout=5)
    try:
        connection.request(
            "POST" if form else "GET",
            path,
            body=urlencode(form) if form else None,
            headers=headers,
        )
        response = connection.getresponse()
        if response.status == 401 and token:
            raise LoginRejected
        if response.status != 200:
            raise ProviderUnavailable
        raw = response.read(65537)
        if len(raw) > 65536:
            raise ProviderUnavailable
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ProviderUnavailable
        return data
    except (OSError, HTTPException, ValueError, RecursionError) as exc:
        raise ProviderUnavailable from exc
    finally:
        connection.close()


def fetch_identity(code: str, verifier: str) -> Identity:
    grant = _request(
        "github.com",
        "/login/oauth/access_token",
        form={
            "client_id": settings.GITHUB_OAUTH_CLIENT_ID,
            "client_secret": settings.GITHUB_OAUTH_CLIENT_SECRET,
            "redirect_uri": _callback(),
            "code": code,
            "code_verifier": verifier,
        },
    )
    if grant.get("error") == "bad_verification_code":
        raise LoginRejected
    token = grant.get("access_token")
    if (
        "error" in grant
        or not isinstance(token, str)
        or not re.fullmatch(r"[!-~]+", token)
    ):
        raise ProviderUnavailable
    profile = _request("api.github.com", "/user", token=token)
    uid, login = profile.get("id"), profile.get("login")
    if type(uid) is not int or not 0 < uid < 2**63:
        raise ProviderUnavailable
    if not isinstance(login, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", login):
        raise ProviderUnavailable
    return Identity(uid, login)
