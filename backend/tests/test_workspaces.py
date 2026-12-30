from unittest.mock import patch
from uuid import uuid4

import pytest
from django.db import IntegrityError, transaction
from django.test import Client

from users.models import User
from workspaces.models import Membership, Role, Workspace
from workspaces.services import add_member, create_workspace

pytestmark = pytest.mark.django_db
BASE = "/api/v1/workspaces"
ME = "/api/v1/auth/me"
JSON = "application/json"


@pytest.fixture
def owner() -> User:
    return User.objects.create_user(username="owner")


@pytest.fixture
def peer() -> User:
    return User.objects.create_user(username="peer", email="hidden@example.test")


@pytest.fixture
def team(owner: User) -> Membership:
    return create_workspace(owner.pk, "Private team")


def test_session_creation_and_csrf(owner: User) -> None:
    client = Client(enforce_csrf_checks=True)
    assert client.get(BASE).status_code == 401
    assert client.post(BASE, {"name": "A"}, content_type=JSON).status_code == 401
    client.force_login(owner)
    assert client.post(BASE, {"name": "A"}, content_type=JSON).status_code == 403
    assert client.get(ME).json()["workspaces"] == []
    response = client.post(
        BASE,
        {"name": "  Team  "},
        content_type=JSON,
        HTTP_X_CSRFTOKEN=client.cookies["csrftoken"].value,
    )
    assert response.status_code == 201
    workspace = Workspace.objects.get()
    expected = {
        "id": str(workspace.pk),
        "name": "Team",
        "owner_id": str(owner.pk),
        "role": "owner",
    }
    assert response.json() == expected
    assert workspace.owner == owner
    assert workspace.memberships.get().user == owner
    assert client.get(ME).json()["workspaces"] == [expected]
    assert client.get(BASE).json() == {"items": [expected], "next_cursor": None}
    assert client.get(f"{BASE}/{workspace.pk}").json() == expected


def test_creation_rollback(owner: User) -> None:
    with (
        patch(
            "workspaces.services.Membership.objects.create", side_effect=IntegrityError
        ),
        pytest.raises(IntegrityError),
    ):
        create_workspace(owner.pk, "No orphan")
    assert not Workspace.objects.exists()


@pytest.mark.parametrize(
    "data",
    [{"name": "  "}, {"name": "a" * 101}, {"name": "Team", "owner_id": str(uuid4())}],
)
def test_reject_invalid_workspace(
    client: Client, owner: User, data: dict[str, str]
) -> None:
    client.force_login(owner)
    assert client.post(BASE, data, content_type=JSON).status_code == 400
    assert not Workspace.objects.exists()


def test_membership_lifecycle(client: Client, team: Membership, peer: User) -> None:
    client.force_login(team.user)
    path = f"{BASE}/{team.workspace_id}/members"
    body = {"user_id": str(peer.pk), "role": "developer"}
    response = client.post(path, body, content_type=JSON)
    assert response.status_code == 201
    member = response.json()
    assert member == {
        **body,
        "id": str(Membership.objects.get(user=peer, workspace=team.workspace).pk),
        "username": "peer",
    }
    assert (
        client.post(path, {**body, "role": "reviewer"}, content_type=JSON).status_code
        == 409
    )
    roster = client.get(path)
    assert "no-store" in roster["Cache-Control"]
    assert member in roster.json()["items"]
    assert b"hidden@example.test" not in roster.content
    target = f"{path}/{member['id']}"
    assert (
        client.patch(target, {"role": "reviewer"}, content_type=JSON).json()["role"]
        == "reviewer"
    )
    second = Client()
    second.force_login(peer)
    assert second.get(ME).json()["workspaces"][0]["role"] == "reviewer"
    assert client.delete(target).status_code == 204
    assert second.get(path).status_code == 404
    assert second.get(ME).json()["workspaces"] == []
    assert client.delete(target).status_code == 404


@pytest.mark.parametrize("role", [Role.DEVELOPER, Role.REVIEWER])
def test_read_only_roles(
    client: Client, team: Membership, peer: User, role: str
) -> None:
    membership = add_member(team.user_id, team.workspace_id, peer.pk, role)
    client.force_login(peer)
    detail = f"{BASE}/{team.workspace_id}"
    path = detail + "/members"
    assert client.get(detail).json()["role"] == role
    assert len(client.get(path).json()["items"]) == 2
    assert (
        client.post(
            path, {"user_id": str(uuid4()), "role": "developer"}, content_type=JSON
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"{path}/{membership.pk}", {"role": "reviewer"}, content_type=JSON
        ).status_code
        == 403
    )
    assert client.delete(f"{path}/{team.pk}").status_code == 403
    assert Membership.objects.count() == 2


def test_cross_workspace_access(client: Client, team: Membership, peer: User) -> None:
    other = create_workspace(peer.pk, "Other")
    client.force_login(peer)
    assert [item["id"] for item in client.get(BASE).json()["items"]] == [
        str(other.workspace_id)
    ]
    assert b"Private team" not in client.get(ME).content
    detail = f"{BASE}/{team.workspace_id}"
    path = detail + "/members"
    assert client.get(detail).status_code == 404
    assert client.get(path).status_code == 404
    assert (
        client.post(
            path, {"user_id": str(peer.pk), "role": "developer"}, content_type=JSON
        ).status_code
        == 404
    )
    # Being an owner elsewhere never authorizes an unrelated membership UUID.
    for uri in (f"{path}/{team.pk}", f"{BASE}/{other.workspace_id}/members/{team.pk}"):
        assert (
            client.patch(uri, {"role": "developer"}, content_type=JSON).status_code
            == 404
        )
        assert client.delete(uri).status_code == 404
    assert Membership.objects.filter(role="owner").count() == 2


def test_no_ownership_changes_or_inactive_members(
    client: Client, team: Membership, peer: User
) -> None:
    client.force_login(team.user)
    path = f"{BASE}/{team.workspace_id}/members"
    target = f"{path}/{team.pk}"
    assert (
        client.patch(target, {"role": "developer"}, content_type=JSON).status_code
        == 409
    )
    assert client.delete(target).status_code == 409
    for role in ("owner", "admin", ""):
        assert (
            client.post(
                path, {"user_id": str(peer.pk), "role": role}, content_type=JSON
            ).status_code
            == 400
        )
    peer.is_active = False
    peer.save()
    assert (
        client.post(
            path, {"user_id": str(peer.pk), "role": "developer"}, content_type=JSON
        ).status_code
        == 404
    )
    assert team.workspace.memberships.get().role == Role.OWNER


def test_database_constraints(team: Membership, peer: User) -> None:
    for user, role in ((team.user, "reviewer"), (peer, "owner"), (peer, "admin")):
        with pytest.raises(IntegrityError), transaction.atomic():
            Membership.objects.create(workspace=team.workspace, user=user, role=role)


def test_cursor_never_expands_visibility(
    client: Client, owner: User, peer: User
) -> None:
    create_workspace(peer.pk, "Hidden")
    client.force_login(owner)
    expected = {
        str(create_workspace(owner.pk, n).workspace_id) for n in ("One", "Two", "Three")
    }
    with patch("workspaces.services.PAGE_SIZE", 2):
        page = client.get(BASE).json()
        assert len(page["items"]) == 2
        more = client.get(BASE, {"cursor": page["next_cursor"]}).json()
        assert len(more["items"]) == 1
        assert more["next_cursor"] is None
        assert {item["id"] for item in page["items"] + more["items"]} == expected
    assert client.get(BASE, {"cursor": "bad"}).status_code == 400
