from django.conf import settings
from django.contrib.auth import login, logout
from django.http import HttpResponseRedirect
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import ensure_csrf_cookie
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from config.probes import Unavailable
from config.serializers import ErrorSerializer
from integrations.github_oauth import LoginRejected, ProviderUnavailable
from users.permissions import authenticated_id
from workspaces.serializers import WorkspaceSummary
from workspaces.services import PAGE_SIZE, memberships_for

from .models import User
from .services import begin_login, finish_login


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "username", "github_user_id")


class SessionSerializer(serializers.Serializer):
    user = UserSerializer()
    workspaces = WorkspaceSummary(many=True)


def _failure(request: Request, *, unavailable: bool) -> HttpResponseRedirect:
    # Browsers return to the UI with a fixed status. Never echo OAuth parameters.
    if request.headers.get("Sec-Fetch-Mode") == "navigate":
        reason = "unavailable" if unavailable else "rejected"
        return HttpResponseRedirect(f"{settings.FRONTEND_URL}/login?error={reason}")
    if unavailable:
        raise Unavailable
    raise ValidationError


@never_cache
@extend_schema(responses={302: None, 503: ErrorSerializer})
@api_view(["GET"])
@permission_classes([AllowAny])
def start(request: Request) -> HttpResponseRedirect:
    try:
        return HttpResponseRedirect(begin_login(request.session))
    except ProviderUnavailable:
        return _failure(request, unavailable=True)


@never_cache
@extend_schema(
    parameters=[
        OpenApiParameter("state", required=True),
        OpenApiParameter("code"),
        OpenApiParameter("error"),
    ],
    responses={302: None, 400: ErrorSerializer, 503: ErrorSerializer},
)
@api_view(["GET"])
@permission_classes([AllowAny])
def callback(request: Request) -> HttpResponseRedirect:
    query = request.query_params
    states = query.getlist("state")
    codes = query.getlist("code")
    state = states[0] if len(states) == 1 else ""
    code = codes[0] if len(codes) == 1 and "error" not in query else ""
    try:
        user = finish_login(request.session, state, code)
    except LoginRejected:
        return _failure(request, unavailable=False)
    except ProviderUnavailable:
        return _failure(request, unavailable=True)
    login(request._request, user)
    return HttpResponseRedirect(f"{settings.FRONTEND_URL}/dashboard")


@never_cache
@ensure_csrf_cookie
@extend_schema(responses={200: SessionSerializer, 401: ErrorSerializer})
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me(request: Request) -> Response:
    return Response(
        SessionSerializer(
            {
                "user": request.user,
                "workspaces": memberships_for(authenticated_id(request))[:PAGE_SIZE],
            }
        ).data
    )


@never_cache
@extend_schema(
    request=None, responses={204: None, 401: ErrorSerializer, 403: ErrorSerializer}
)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def sign_out(request: Request) -> Response:
    logout(request._request)
    return Response(status=204)
