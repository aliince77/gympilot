from django.urls import path
from .views import MemberImportView, MemberListCreateView

urlpatterns = [
    path("", MemberListCreateView.as_view(), name="member-list-create"),
    path("import/", MemberImportView.as_view(), name="member-import"),
]
