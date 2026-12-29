import uuid

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    github_user_id = models.PositiveBigIntegerField(unique=True, null=True)
    # DATABASE.md allows absent email for private GitHub profiles.
    email = models.EmailField(blank=True, null=True)  # type: ignore[assignment]
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "users"
