from django.urls import path
from .views import (
    MembershipCreateView,
    MembershipFreezeView,
    MembershipPlanListCreateView,
    MembershipUpgradeView,
)

urlpatterns = [
    path("plans/", MembershipPlanListCreateView.as_view(), name="plan-list-create"),
    path("", MembershipCreateView.as_view(), name="membership-create"),
    path("<uuid:membership_id>/freeze/", MembershipFreezeView.as_view(), name="membership-freeze"),
    path("<uuid:membership_id>/upgrade/", MembershipUpgradeView.as_view(), name="membership-upgrade"),
]
