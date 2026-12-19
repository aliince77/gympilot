from django.urls import path
from .views import BranchDetailView, BranchListCreateView

urlpatterns = [
    path("", BranchListCreateView.as_view(), name="branch-list-create"),
    path("<uuid:branch_id>/", BranchDetailView.as_view(), name="branch-detail"),
]
