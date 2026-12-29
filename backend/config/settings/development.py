from django.core.management.utils import get_random_secret_key

from .base import *  # noqa: F403
from .base import SECRET_KEY, getenv

SECRET_KEY = SECRET_KEY or get_random_secret_key()
DEBUG = getenv("DEBUG", "false").lower() == "true"
