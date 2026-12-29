import logging
from http import HTTPStatus
from typing import Any
from uuid import uuid4

from rest_framework.exceptions import NotAuthenticated
from rest_framework.response import Response
from rest_framework.views import exception_handler


def handle_exception(exc: Exception, context: dict[str, Any]) -> Response:
    response = exception_handler(exc, context)
    if response is None:
        response = Response(status=500)
    if isinstance(exc, NotAuthenticated):
        response.status_code = 401
    status = HTTPStatus(response.status_code)
    request_id = str(uuid4())
    if status >= 500:
        logging.getLogger(__name__).error("API failure %s %s", status.name, request_id)
    response.data = {
        "error": {
            "code": status.name,
            "message": status.phrase,
            "request_id": request_id,
        }
    }
    return response
