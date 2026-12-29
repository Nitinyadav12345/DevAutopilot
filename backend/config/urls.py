from django.urls import path
from drf_spectacular.utils import extend_schema
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework import serializers
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
)
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response

from .probes import check_dependencies


class StatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=["ok", "ready"])


class ErrorDetailSerializer(serializers.Serializer):
    code = serializers.CharField()
    message = serializers.CharField()
    request_id = serializers.UUIDField()


class ErrorSerializer(serializers.Serializer):
    error = ErrorDetailSerializer()


@extend_schema(responses=StatusSerializer)
@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def health(request: Request) -> Response:
    return Response({"status": "ok"})


@extend_schema(responses={200: StatusSerializer, 503: ErrorSerializer})
@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def readiness(request: Request) -> Response:
    check_dependencies()
    return Response({"status": "ready"})


urlpatterns = [
    path("api/v1/health/", health),
    path("api/v1/readiness/", readiness),
    path("api/v1/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/v1/docs/", SpectacularSwaggerView.as_view(url_name="schema")),
]
