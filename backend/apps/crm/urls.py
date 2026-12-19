from django.urls import path
from .views import (
    LeadDetailView,
    LeadListCreateView,
    SupportTicketDetailView,
    SupportTicketListCreateView,
)

urlpatterns = [
    path("leads/", LeadListCreateView.as_view(), name="lead-list-create"),
    path("leads/<uuid:lead_id>/", LeadDetailView.as_view(), name="lead-detail"),
    path("support-tickets/", SupportTicketListCreateView.as_view(), name="support-ticket-list-create"),
    path(
        "support-tickets/<uuid:ticket_id>/",
        SupportTicketDetailView.as_view(),
        name="support-ticket-detail",
    ),
]
