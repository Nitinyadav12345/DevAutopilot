from uuid import UUID

from django.db.models import QuerySet
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from config.serializers import ErrorSerializer
from users.permissions import authenticated_id

from . import services
from .models import Membership
from .serializers import (
    AddMember,
    ChangeRole,
    CreateWorkspace,
    CursorQuery,
    MemberPage,
    MemberSerializer,
    WorkspacePage,
    WorkspaceSummary,
)

READ_ERRORS = {401: ErrorSerializer, 404: ErrorSerializer}
WRITE_ERRORS = {
    **READ_ERRORS,
    400: ErrorSerializer,
    403: ErrorSerializer,
    409: ErrorSerializer,
}


def _page(
    request: Request,
    rows: QuerySet[Membership],
    schema: type[WorkspacePage] | type[MemberPage],
) -> Response:
    params = CursorQuery(data=request.query_params)
    params.is_valid(raise_exception=True)
    if cursor := params.validated_data.get("cursor"):
        rows = rows.filter(id__gt=cursor)
    size = services.PAGE_SIZE
    results = list(rows[: size + 1])
    next_cursor = results[size - 1].pk if len(results) > size else None
    return Response(schema({"items": results[:size], "next_cursor": next_cursor}).data)


@method_decorator(never_cache, name="dispatch")
class WorkspaceAPI(APIView):
    permission_classes = [IsAuthenticated]


class Workspaces(WorkspaceAPI):
    @extend_schema(
        operation_id="workspaces_list",
        parameters=[CursorQuery],
        responses={200: WorkspacePage, 400: ErrorSerializer, 401: ErrorSerializer},
    )
    def get(self, request: Request) -> Response:
        return _page(
            request, services.memberships_for(authenticated_id(request)), WorkspacePage
        )

    @extend_schema(
        request=CreateWorkspace,
        responses={
            201: WorkspaceSummary,
            400: ErrorSerializer,
            401: ErrorSerializer,
            403: ErrorSerializer,
        },
    )
    def post(self, request: Request) -> Response:
        data = CreateWorkspace(data=request.data)
        data.is_valid(raise_exception=True)
        membership = services.create_workspace(
            authenticated_id(request), **data.validated_data
        )
        return Response(WorkspaceSummary(membership).data, status=201)


class WorkspaceDetail(WorkspaceAPI):
    @extend_schema(responses={200: WorkspaceSummary, **READ_ERRORS})
    def get(self, request: Request, workspace_id: UUID) -> Response:
        membership = services.require_membership(
            authenticated_id(request), workspace_id
        )
        return Response(WorkspaceSummary(membership).data)


class Members(WorkspaceAPI):
    @extend_schema(
        operation_id="workspace_members_list",
        parameters=[CursorQuery],
        responses={200: MemberPage, 400: ErrorSerializer, **READ_ERRORS},
    )
    def get(self, request: Request, workspace_id: UUID) -> Response:
        return _page(
            request,
            services.roster(authenticated_id(request), workspace_id),
            MemberPage,
        )

    @extend_schema(request=AddMember, responses={201: MemberSerializer, **WRITE_ERRORS})
    def post(self, request: Request, workspace_id: UUID) -> Response:
        data = AddMember(data=request.data)
        data.is_valid(raise_exception=True)
        member = services.add_member(
            authenticated_id(request), workspace_id, **data.validated_data
        )
        return Response(MemberSerializer(member).data, status=201)


class MemberDetail(WorkspaceAPI):
    @extend_schema(
        request=ChangeRole, responses={200: MemberSerializer, **WRITE_ERRORS}
    )
    def patch(self, request: Request, workspace_id: UUID, member_id: UUID) -> Response:
        data = ChangeRole(data=request.data)
        data.is_valid(raise_exception=True)
        member = services.change_role(
            authenticated_id(request), workspace_id, member_id, **data.validated_data
        )
        return Response(MemberSerializer(member).data)

    @extend_schema(responses={204: None, **WRITE_ERRORS})
    def delete(self, request: Request, workspace_id: UUID, member_id: UUID) -> Response:
        services.remove_member(authenticated_id(request), workspace_id, member_id)
        return Response(status=204)
