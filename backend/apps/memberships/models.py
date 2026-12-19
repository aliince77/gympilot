from django.db import models
from apps.core.models import TenantScopedModel


class MembershipStatus(models.TextChoices):
    PENDING_ACTIVATION = "pending_activation", "Aktivasyon Bekliyor"
    ACTIVE = "active", "Aktif"
    FROZEN = "frozen", "Dondurulmuş"
    EXPIRED = "expired", "Süresi Doldu"
    CANCELLED = "cancelled", "İptal Edildi"
    TRANSFERRED = "transferred", "Devredildi / Yükseltildi"


class MembershipPlan(TenantScopedModel):
    """Configurable membership package definition."""

    name = models.CharField(max_length=120)
    duration_days = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=8, default="TRY")
    entry_limit = models.PositiveIntegerField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ("tenant", "name")

    def __str__(self):
        return f"{self.name} ({self.price} {self.currency})"


class Membership(TenantScopedModel):
    """Member subscription instance."""

    member = models.ForeignKey(
        "members.Member",
        on_delete=models.CASCADE,
        related_name="memberships",
    )
    plan = models.ForeignKey(
        MembershipPlan,
        on_delete=models.PROTECT,
        related_name="memberships",
    )
    branch = models.ForeignKey(
        "tenants.Branch",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="memberships",
    )
    status = models.CharField(
        max_length=24, choices=MembershipStatus.choices, default=MembershipStatus.ACTIVE
    )
    start_date = models.DateField()
    end_date = models.DateField()
    remaining_entries = models.PositiveIntegerField(null=True, blank=True)


class MembershipFreeze(TenantScopedModel):
    """Audit record for a membership freeze window."""

    membership = models.ForeignKey(
        Membership,
        on_delete=models.CASCADE,
        related_name="freezes",
    )
    start_date = models.DateField()
    end_date = models.DateField()
    days_extended = models.PositiveIntegerField()
    reason = models.CharField(max_length=255, blank=True, default="")
