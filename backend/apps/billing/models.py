from django.db import models
from apps.core.models import TenantScopedModel


class PaymentMethod(models.TextChoices):
    CASH = "cash", "Nakit"
    POS = "pos", "Fiziksel POS"
    BANK_TRANSFER = "bank_transfer", "Havale / EFT"
    ONLINE = "online", "Online Sanal POS"


class PaymentStatus(models.TextChoices):
    INITIATED = "initiated", "Başlatıldı"
    SUCCEEDED = "succeeded", "Başarılı"
    FAILED = "failed", "Başarısız"
    PARTIALLY_REFUNDED = "partially_refunded", "Kısmi İade"
    REFUNDED = "refunded", "Tam İade"


class LedgerDirection(models.TextChoices):
    DEBIT = "debit", "Borç (+)"
    CREDIT = "credit", "Alacak / Ödeme (-)"


class LedgerEntryType(models.TextChoices):
    MEMBERSHIP_CHARGE = "membership_charge", "Üyelik Paketi Ücreti"
    UPGRADE_CHARGE = "upgrade_charge", "Paket Yükseltme Farkı"
    PAYMENT = "payment", "Tahsilat"
    REFUND_REVERSAL = "refund_reversal", "İade Ters Kaydı"
    ADJUSTMENT = "adjustment", "Düzeltme"


class PaymentTransaction(TenantScopedModel):
    """Idempotent payment transaction record."""

    member = models.ForeignKey(
        "members.Member",
        on_delete=models.CASCADE,
        related_name="payments",
    )
    membership = models.ForeignKey(
        "memberships.Membership",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="payments",
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    refunded_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    method = models.CharField(max_length=24, choices=PaymentMethod.choices)
    status = models.CharField(
        max_length=24, choices=PaymentStatus.choices, default=PaymentStatus.SUCCEEDED
    )
    idempotency_key = models.CharField(max_length=64)
    note = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "idempotency_key"],
                name="uniq_payment_idempotency_per_tenant",
            )
        ]


class LedgerEntry(TenantScopedModel):
    """Append-only accounting ledger entry for member balance calculation."""

    member = models.ForeignKey(
        "members.Member",
        on_delete=models.CASCADE,
        related_name="ledger_entries",
    )
    membership = models.ForeignKey(
        "memberships.Membership",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ledger_entries",
    )
    payment = models.ForeignKey(
        PaymentTransaction,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ledger_entries",
    )
    entry_type = models.CharField(max_length=32, choices=LedgerEntryType.choices)
    direction = models.CharField(max_length=16, choices=LedgerDirection.choices)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    description = models.CharField(max_length=255)

    class Meta:
        ordering = ["created_at", "id"]
