from django.urls import path
from .views import (
    EquipmentListCreateView,
    MaintenanceTicketDetailView,
    MaintenanceTicketListCreateView,
    StaffShiftListCreateView,
)

urlpatterns = [
    path("shifts/", StaffShiftListCreateView.as_view(), name="shift-list-create"),
    path("equipment/", EquipmentListCreateView.as_view(), name="equipment-list-create"),
    path(
        "maintenance-tickets/",
        MaintenanceTicketListCreateView.as_view(),
        name="maintenance-ticket-list-create",
    ),
    path(
        "maintenance-tickets/<uuid:ticket_id>/",
        MaintenanceTicketDetailView.as_view(),
        name="maintenance-ticket-detail",
    ),
]
