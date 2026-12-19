from django.db import models
from django.utils import timezone
from apps.core.models import TenantScopedModel


class CheckInStatus(models.TextChoices):
    CHECKED_IN = "checked_in", "İçeride"
    CHECKED_OUT = "checked_out", "Çıkış Yapıldı"
    AUTO_CHECKED_OUT = "auto_checked_out", "Otomatik Çıkış (TTL)"


class CheckInEvent(TenantScopedModel):
    """Records physical or manual check-in / check-out events for a member."""

    branch = models.ForeignKey(
        "tenants.Branch",
        on_delete=models.CASCADE,
        related_name="check_in_events",
    )
    member = models.ForeignKey(
        "members.Member",
        on_delete=models.CASCADE,
        related_name="check_in_events",
    )
    booking = models.OneToOneField(
        "booking.Booking",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="check_in_event",
    )
    status = models.CharField(
        max_length=24, choices=CheckInStatus.choices, default=CheckInStatus.CHECKED_IN
    )
    checked_in_at = models.DateTimeField(default=timezone.now)
    expected_checkout_at = models.DateTimeField()
    checked_out_at = models.DateTimeField(null=True, blank=True)


class TurnstileDirection(models.TextChoices):
    IN = "in", "Giriş"
    OUT = "out", "Çıkış"
    BOTH = "both", "Çift Yön"


class TurnstileDevice(TenantScopedModel):
    """Registered physical turnstile / gate controller authenticated by device_key."""

    branch = models.ForeignKey(
        "tenants.Branch",
        on_delete=models.CASCADE,
        related_name="turnstiles",
    )
    name = models.CharField(max_length=100)
    device_key = models.CharField(max_length=64, unique=True)
    direction = models.CharField(
        max_length=10, choices=TurnstileDirection.choices, default=TurnstileDirection.BOTH
    )
    is_active = models.BooleanField(default=True)
