from django.db import models
from django.db.models import F, Q
from apps.core.models import TenantScopedModel


class TimeSlot(TenantScopedModel):
    """Reservable time window for a specific branch and date."""

    branch = models.ForeignKey(
        "tenants.Branch",
        on_delete=models.CASCADE,
        related_name="time_slots",
    )
    slot_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    max_capacity = models.PositiveIntegerField()
    walkin_reserved = models.PositiveIntegerField(default=0)
    reserved_count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["slot_date", "start_time"]
        constraints = [
            models.UniqueConstraint(
                fields=["branch", "slot_date", "start_time"],
                name="uniq_timeslot_per_branch_start",
            ),
            models.CheckConstraint(
                condition=Q(reserved_count__lte=F("max_capacity") - F("walkin_reserved")),
                name="chk_timeslot_capacity",
            ),
        ]

    @property
    def available_spots(self) -> int:
        return max(0, self.max_capacity - self.walkin_reserved - self.reserved_count)

    @property
    def density_label(self) -> str:
        if self.max_capacity <= 0:
            return "çok yoğun"
        ratio = (self.reserved_count + self.walkin_reserved) / self.max_capacity
        if ratio < 0.25:
            return "çok sakin"
        if ratio < 0.50:
            return "sakin"
        if ratio < 0.75:
            return "orta"
        if ratio < 0.90:
            return "yoğun"
        return "çok yoğun"


class BookingStatus(models.TextChoices):
    CONFIRMED = "confirmed", "Onaylandı"
    WAITLISTED = "waitlisted", "Bekleme Listesinde"
    INVITED = "invited", "Davet Edildi"
    CHECKED_IN = "checked_in", "Giriş Yapıldı"
    COMPLETED = "completed", "Tamamlandı"
    CANCELLED = "cancelled", "İptal Edildi"
    NO_SHOW = "no_show", "Gelmedi"
    EXPIRED = "expired", "Süresi Doldu"


class Booking(TenantScopedModel):
    """Member reservation for a TimeSlot."""

    time_slot = models.ForeignKey(
        TimeSlot,
        on_delete=models.CASCADE,
        related_name="bookings",
    )
    member = models.ForeignKey(
        "members.Member",
        on_delete=models.CASCADE,
        related_name="bookings",
    )
    membership = models.ForeignKey(
        "memberships.Membership",
        on_delete=models.PROTECT,
        related_name="bookings",
    )
    status = models.CharField(
        max_length=20, choices=BookingStatus.choices, default=BookingStatus.CONFIRMED
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["time_slot", "member"],
                condition=Q(status__in=["confirmed", "invited", "checked_in"]),
                name="uniq_active_booking_per_slot_member",
            )
        ]


class WaitlistStatus(models.TextChoices):
    WAITING = "waiting", "Sırada"
    INVITED = "invited", "Davet Gönderildi"
    ACCEPTED = "accepted", "Kabul Edildi"
    EXPIRED = "expired", "Süresi Doldu"
    SKIPPED = "skipped", "Üyelik Geçersizliği Nedeniyle Atlandı"
    CANCELLED = "cancelled", "İptal Edildi"


class WaitlistEntry(TenantScopedModel):
    """Queue entry when a TimeSlot is full."""

    time_slot = models.ForeignKey(
        TimeSlot,
        on_delete=models.CASCADE,
        related_name="waitlist_entries",
    )
    member = models.ForeignKey(
        "members.Member",
        on_delete=models.CASCADE,
        related_name="waitlist_entries",
    )
    membership = models.ForeignKey(
        "memberships.Membership",
        on_delete=models.PROTECT,
        related_name="waitlist_entries",
    )
    status = models.CharField(
        max_length=20, choices=WaitlistStatus.choices, default=WaitlistStatus.WAITING
    )
    invited_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["created_at"]
