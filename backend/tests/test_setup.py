from uuid import UUID

import pytest
from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import IntegrityError, connection, transaction

from config.asgi import application


def test_bootstrap() -> None:
    assert "http" in application.application_mapping
    assert apps.get_model("users.User") is get_user_model()
    assert connection.vendor == "postgresql"


@pytest.mark.django_db
def test_user_identity() -> None:
    users = get_user_model().objects
    user = users.create_user(username="developer", github_user_id=123)
    assert isinstance(user.pk, UUID)
    assert not user.has_usable_password()
    with pytest.raises(IntegrityError), transaction.atomic():
        users.create_user(username="duplicate", github_user_id=123)
