from django.conf import settings
from django.db import DatabaseError, connection
from redis import Redis, RedisError
from rest_framework.exceptions import APIException


class Unavailable(APIException):
    status_code = 503


def check_dependencies() -> None:
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            if cursor.fetchone() != (1,):
                raise Unavailable()
        for url in {
            settings.REDIS_URL,
            settings.CELERY_BROKER_URL,
            settings.CELERY_RESULT_BACKEND,
        }:
            with Redis.from_url(
                url, socket_connect_timeout=1, socket_timeout=1
            ) as client:
                if not client.ping():
                    raise Unavailable()
    except (DatabaseError, RedisError, ValueError, OSError) as exc:
        raise Unavailable() from exc
