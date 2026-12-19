from django.urls import path
from .views import (
    AiCoachView,
    BranchDensityForecastView,
    BusinessKpiSummaryView,
    BusinessPeriodOverviewView,
    RetentionInactiveMembersView,
    RetentionNudgeView,
)

urlpatterns = [
    path("business-kpis/", BusinessKpiSummaryView.as_view(), name="business-kpis"),
    path("business-overview/", BusinessPeriodOverviewView.as_view(), name="business-overview"),
    path(
        "branches/<uuid:branch_id>/density-forecast/",
        BranchDensityForecastView.as_view(),
        name="branch-density-forecast",
    ),
    path("ai-coach/", AiCoachView.as_view(), name="ai-coach"),
    path(
        "retention/inactive-members/",
        RetentionInactiveMembersView.as_view(),
        name="retention-inactive-members",
    ),
    path("retention/nudge/", RetentionNudgeView.as_view(), name="retention-nudge"),
]
