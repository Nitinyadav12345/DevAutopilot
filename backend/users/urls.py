from django.urls import path

from . import views

urlpatterns = [
    path("github/start", views.start, name="github-start"),
    path("github/callback", views.callback, name="github-callback"),
    path("me", views.me, name="auth-me"),
    path("logout", views.sign_out, name="auth-logout"),
]
