import secrets

from django.contrib.auth.hashers import make_password
from django.contrib.sessions.backends.base import SessionBase
from django.core.cache import cache
from django.db import IntegrityError
from django.utils.crypto import constant_time_compare
from redis.exceptions import RedisError

from integrations import github_oauth as github

from .models import User

STATE_KEY = "github_oauth_state"
STATE_TTL = 600


def begin_login(session: SessionBase) -> str:
    state = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(64)
    url = github.authorization_url(state, verifier)
    try:
        cache.set(f"oauth:{state}", verifier, timeout=STATE_TTL)
    except RedisError as exc:
        raise github.ProviderUnavailable from exc
    session[STATE_KEY] = state
    return url


def _consume_state(session: SessionBase, state: str) -> str:
    expected = session.get(STATE_KEY)
    if not expected or not constant_time_compare(expected, state):
        raise github.LoginRejected
    key = f"oauth:{expected}"
    try:
        verifier = cache.get(key)
        # Only the callback winning the atomic Redis delete may use the verifier.
        if not verifier or not cache.delete(key):
            raise github.LoginRejected
    except RedisError as exc:
        raise github.ProviderUnavailable from exc
    del session[STATE_KEY]
    return verifier


def finish_login(session: SessionBase, state: str, code: str) -> User:
    verifier = _consume_state(session, state)
    if not code or len(code) > 512:
        raise github.LoginRejected
    identity = github.fetch_identity(code, verifier)
    # Only the immutable numeric ID can identify an existing account. A login
    # may have been renamed, recycled or reserved by an unrelated local user.
    defaults = {"username": identity.login, "password": make_password(None)}
    try:
        user, _ = User.objects.get_or_create(
            github_user_id=identity.id, defaults=defaults
        )
    except IntegrityError:
        defaults["username"] = f"github_{secrets.token_hex(12)}"
        user, _ = User.objects.get_or_create(
            github_user_id=identity.id, defaults=defaults
        )
    if not user.is_active:
        raise github.LoginRejected
    return user
