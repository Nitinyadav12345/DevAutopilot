from django.urls import path

from . import views

urlpatterns = [
    path("workspaces", views.Workspaces.as_view(), name="workspaces"),
    path(
        "workspaces/<uuid:workspace_id>",
        views.WorkspaceDetail.as_view(),
        name="workspace",
    ),
    path(
        "workspaces/<uuid:workspace_id>/members",
        views.Members.as_view(),
        name="members",
    ),
    path(
        "workspaces/<uuid:workspace_id>/members/<uuid:member_id>",
        views.MemberDetail.as_view(),
        name="member",
    ),
]
