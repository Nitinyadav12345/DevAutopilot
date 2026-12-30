from typing import Any

from rest_framework import serializers

from .models import Role
from .services import ASSIGNABLE_ROLES


class WorkspaceSummary(serializers.Serializer):
    id = serializers.UUIDField(source="workspace_id")
    name = serializers.CharField(source="workspace.name")
    owner_id = serializers.UUIDField(source="workspace.owner_id")
    role = serializers.ChoiceField(choices=Role.choices)


class MemberSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    user_id = serializers.UUIDField()
    username = serializers.CharField(source="user.username")
    role = serializers.ChoiceField(choices=Role.choices)


class WorkspacePage(serializers.Serializer):
    items = WorkspaceSummary(many=True)
    next_cursor = serializers.UUIDField(allow_null=True)


class MemberPage(serializers.Serializer):
    items = MemberSerializer(many=True)
    next_cursor = serializers.UUIDField(allow_null=True)


class StrictInput(serializers.Serializer):
    def to_internal_value(self, data: Any) -> dict[str, Any]:
        if not isinstance(data, dict) or set(data) - set(self.fields):
            raise serializers.ValidationError(
                {"non_field_errors": ["Unexpected fields"]}
            )
        return super().to_internal_value(data)


class CursorQuery(StrictInput):
    cursor = serializers.UUIDField(required=False)


class CreateWorkspace(StrictInput):
    name = serializers.CharField(max_length=100)


class ChangeRole(StrictInput):
    role = serializers.ChoiceField(choices=ASSIGNABLE_ROLES)


class AddMember(ChangeRole):
    user_id = serializers.UUIDField()
