from uuid import UUID

from rest_framework.exceptions import NotAuthenticated
from rest_framework.request import Request


def authenticated_id(request: Request) -> UUID:
    actor_id = request.user.pk
    if actor_id is None:
        raise NotAuthenticated
    return actor_id
