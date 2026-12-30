from uuid import UUID

from django.db import transaction
from django.db.models import QuerySet
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import APIException, PermissionDenied, ValidationError

from users.models import User

from .models import Membership, Role, Workspace

PAGE_SIZE = 100
ASSIGNABLE_ROLES = (Role.DEVELOPER, Role.REVIEWER)


class MembershipConflict(APIException):
    status_code = 409


def memberships_for(actor_id: UUID) -> QuerySet[Membership]:
    return (
        Membership.objects.filter(user_id=actor_id)
        .select_related("workspace")
        .order_by("id")
    )


def require_membership(actor_id: UUID, workspace_id: UUID) -> Membership:
    return get_object_or_404(memberships_for(actor_id), workspace_id=workspace_id)


def roster(actor_id: UUID, workspace_id: UUID) -> QuerySet[Membership]:
    require_membership(actor_id, workspace_id)
    # Keep the read scoped even if access changes before the queryset is evaluated.
    return (
        Membership.objects.filter(
            workspace_id=workspace_id, workspace__memberships__user_id=actor_id
        )
        .select_related("user")
        .order_by("id")
    )


@transaction.atomic
def create_workspace(actor_id: UUID, name: str) -> Membership:
    workspace = Workspace.objects.create(name=name, owner_id=actor_id)
    return Membership.objects.create(
        workspace=workspace, user_id=actor_id, role=Role.OWNER
    )


def _lock_owned_workspace(actor_id: UUID, workspace_id: UUID) -> Workspace:
    # Serialize membership writes per workspace and require both owner records.
    membership = get_object_or_404(
        memberships_for(actor_id).select_for_update(of=("workspace",)),
        workspace_id=workspace_id,
    )
    workspace = membership.workspace
    if membership.role != Role.OWNER or workspace.owner_id != actor_id:
        raise PermissionDenied
    return workspace


def _validate_role(role: str) -> None:
    if role not in ASSIGNABLE_ROLES:
        raise ValidationError


@transaction.atomic
def add_member(
    actor_id: UUID, workspace_id: UUID, user_id: UUID, role: str
) -> Membership:
    workspace = _lock_owned_workspace(actor_id, workspace_id)
    _validate_role(role)
    user = get_object_or_404(User, pk=user_id, is_active=True)
    member, created = Membership.objects.get_or_create(
        workspace=workspace, user=user, defaults={"role": role}
    )
    if not created:
        raise MembershipConflict
    return member


def _editable_member(actor_id: UUID, workspace_id: UUID, member_id: UUID) -> Membership:
    workspace = _lock_owned_workspace(actor_id, workspace_id)
    member = get_object_or_404(workspace.memberships, pk=member_id)
    if member.role == Role.OWNER or member.user_id == workspace.owner_id:
        raise MembershipConflict
    return member


@transaction.atomic
def change_role(
    actor_id: UUID, workspace_id: UUID, member_id: UUID, role: str
) -> Membership:
    member = _editable_member(actor_id, workspace_id, member_id)
    _validate_role(role)
    member.role = role
    member.save(update_fields=["role"])
    return member


@transaction.atomic
def remove_member(actor_id: UUID, workspace_id: UUID, member_id: UUID) -> None:
    _editable_member(actor_id, workspace_id, member_id).delete()
