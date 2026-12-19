from django.urls import path
from .views import (
    BranchOccupancyView,
    CheckInView,
    CheckOutView,
    QrTokenView,
    TurnstileScanView,
)

urlpatterns = [
    path("qr-token/", QrTokenView.as_view(), name="qr-token"),
    path("check-in/", CheckInView.as_view(), name="check-in"),
    path("check-out/", CheckOutView.as_view(), name="check-out"),
    path("branches/<uuid:branch_id>/occupancy/", BranchOccupancyView.as_view(), name="branch-occupancy"),
    path("turnstile/scan/", TurnstileScanView.as_view(), name="turnstile-scan"),
]
