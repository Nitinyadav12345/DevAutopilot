from unittest.mock import patch
from uuid import UUID

import pytest
from django.db import OperationalError
from django.test import Client
from redis import RedisError


def test_liveness_without_dependencies(client: Client) -> None:
    with patch("config.probes.Redis.from_url", side_effect=AssertionError):
        assert client.get("/api/v1/health/").json() == {"status": "ok"}


@pytest.mark.django_db
def test_ready(client: Client) -> None:
    assert client.get("/api/v1/readiness/").json() == {"status": "ready"}


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("target", "failure"),
    [
        ("config.probes.connection.cursor", OperationalError),
        ("config.probes.Redis.from_url", RedisError),
    ],
)
def test_unavailable(client: Client, target: str, failure: type[Exception]) -> None:
    with patch(target, side_effect=failure("private connection detail")):
        response = client.get("/api/v1/readiness/")
    assert response.status_code == 503
    error = response.json()["error"]
    assert UUID(error["request_id"])
    assert error["code"] == "SERVICE_UNAVAILABLE"
    assert b"private" not in response.content


def test_method_error(client: Client) -> None:
    response = client.post("/api/v1/health/")
    assert response.status_code == 405
    assert response.json()["error"]["code"] == "METHOD_NOT_ALLOWED"


def test_api_docs(client: Client) -> None:
    assert b"SwaggerUIBundle" in client.get("/api/v1/docs/").content
    schema = client.get("/api/v1/schema/?format=json").json()
    assert "503" in schema["paths"]["/api/v1/readiness/"]["get"]["responses"]
