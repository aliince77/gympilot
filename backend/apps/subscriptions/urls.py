from django.urls import path
from .views import AssignTenantSubscriptionView, SaasPlanListCreateView

urlpatterns = [
    path("plans/", SaasPlanListCreateView.as_view(), name="saas-plan-list-create"),
    path("assign/", AssignTenantSubscriptionView.as_view(), name="saas-subscription-assign"),
]
