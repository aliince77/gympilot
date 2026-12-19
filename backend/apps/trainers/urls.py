from django.urls import path
from .views import (
    GroupClassAttendanceMarkView,
    GroupClassEnrollView,
    GroupClassListCreateView,
    PTPackageListCreateView,
    PTSessionCancelView,
    PTSessionCreateView,
    TrainerListCreateView,
)

urlpatterns = [
    path("profiles/", TrainerListCreateView.as_view(), name="trainer-list-create"),
    path("pt-packages/", PTPackageListCreateView.as_view(), name="pt-package-list-create"),
    path("pt-sessions/", PTSessionCreateView.as_view(), name="pt-session-create"),
    path("pt-sessions/<uuid:session_id>/cancel/", PTSessionCancelView.as_view(), name="pt-session-cancel"),
    path("classes/", GroupClassListCreateView.as_view(), name="group-class-list-create"),
    path("classes/<uuid:class_id>/enroll/", GroupClassEnrollView.as_view(), name="group-class-enroll"),
    path(
        "classes/<uuid:class_id>/attendance/",
        GroupClassAttendanceMarkView.as_view(),
        name="group-class-attendance",
    ),
]
