from django.urls import path
from .views import AiCoachView, BranchDensityForecastView, BusinessKpiSummaryView

urlpatterns = [
    path("business-kpis/", BusinessKpiSummaryView.as_view(), name="business-kpis"),
    path(
        "branches/<uuid:branch_id>/density-forecast/",
        BranchDensityForecastView.as_view(),
        name="branch-density-forecast",
    ),
    path("ai-coach/", AiCoachView.as_view(), name="ai-coach"),
]
