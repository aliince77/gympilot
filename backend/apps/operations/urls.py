from django.urls import path
from .views import (
    EquipmentListCreateView,
    LockerAssignView,
    LockerListCreateView,
    LockerReleaseView,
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
    path("lockers/", LockerListCreateView.as_view(), name="locker-list-create"),
    path("lockers/<uuid:locker_id>/assign/", LockerAssignView.as_view(), name="locker-assign"),
    path("lockers/<uuid:locker_id>/release/", LockerReleaseView.as_view(), name="locker-release"),
]
