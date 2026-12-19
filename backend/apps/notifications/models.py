from django.db import models
from django.db.models import Q
from apps.core.models import TenantScopedModel


class NotificationCategory(models.TextChoices):
    TRANSACTIONAL = "transactional", "İşlemsel"
    MARKETING = "marketing", "Pazarlama"


class NotificationChannel(models.TextChoices):
    IN_APP = "in_app", "Uygulama İçi"
    EMAIL = "email", "E-Posta"
    PUSH = "push", "Anlık Bildirim"
    SMS = "sms", "SMS"


class NotificationStatus(models.TextChoices):
    PENDING = "pending", "Bekliyor"
    SENT = "sent", "Gönderildi"
    SKIPPED_NO_CONSENT = "skipped_no_consent", "İzin Olmadığı İçin Atlandı"
    FAILED = "failed", "Başarısız"


class NotificationPreference(TenantScopedModel):
    """Member opt-in preferences separating transactional from marketing."""

    member = models.OneToOneField(
        "members.Member",
        on_delete=models.CASCADE,
        related_name="notification_preference",
    )
    allow_marketing_email = models.BooleanField(default=False)
    allow_marketing_sms = models.BooleanField(default=False)
    allow_push = models.BooleanField(default=True)


class NotificationLog(TenantScopedModel):
    """Deduplicated notification delivery log."""

    member = models.ForeignKey(
        "members.Member",
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    category = models.CharField(
        max_length=20, choices=NotificationCategory.choices, default=NotificationCategory.TRANSACTIONAL
    )
    channel = models.CharField(
        max_length=16, choices=NotificationChannel.choices, default=NotificationChannel.IN_APP
    )
    title = models.CharField(max_length=150)
    body = models.TextField()
    status = models.CharField(
        max_length=24, choices=NotificationStatus.choices, default=NotificationStatus.PENDING
    )
    dedup_key = models.CharField(max_length=120, blank=True, default="")

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "dedup_key"],
                condition=Q(dedup_key__gt=""),
                name="uniq_notification_dedup_per_tenant",
            )
        ]
