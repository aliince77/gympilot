from django.urls import path
from .views import (
    BookingCancelView,
    BookingCreateView,
    BranchSlotListCreateView,
    WaitlistAcceptView,
    WaitlistCreateView,
)

urlpatterns = [
    path("branches/<uuid:branch_id>/slots/", BranchSlotListCreateView.as_view(), name="branch-slots"),
    path("bookings/", BookingCreateView.as_view(), name="booking-create"),
    path("bookings/<uuid:booking_id>/cancel/", BookingCancelView.as_view(), name="booking-cancel"),
    path("waitlist/", WaitlistCreateView.as_view(), name="waitlist-create"),
    path("waitlist/<uuid:waitlist_id>/accept/", WaitlistAcceptView.as_view(), name="waitlist-accept"),
]
