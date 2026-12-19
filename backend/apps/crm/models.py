from django.conf import settings
from django.db import models
from apps.core.models import TenantScopedModel


class LeadStage(models.TextChoices):
    NEW = "new", "Yeni"
    CONTACTED = "contacted", "Görüşüldü"
    TRIAL = "trial", "Deneme"
    OFFERED = "offered", "Teklif"
    CONVERTED = "converted", "Üyeye Dönüştü"
    NOT_INTERESTED = "not_interested", "İlgilenmiyor"


class Lead(TenantScopedModel):
    """Prospective gym member tracked through CRM funnel stages."""

    branch = models.ForeignKey(
        "tenants.Branch",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="leads",
    )
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=32)
    email = models.EmailField(blank=True, default="")
    stage = models.CharField(max_length=24, choices=LeadStage.choices, default=LeadStage.NEW)
    notes = models.TextField(blank=True, default="")
    marketing_consent = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]


class SupportTicketStatus(models.TextChoices):
    OPEN = "open", "Açık"
    IN_PROGRESS = "in_progress", "İnceleniyor"
    RESOLVED = "resolved", "Çözüldü"
    CLOSED = "closed", "Kapatıldı"


class SupportTicket(TenantScopedModel):
    """Member support or complaint ticket."""

    member = models.ForeignKey(
        "members.Member",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="support_tickets",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="created_support_tickets",
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_support_tickets",
    )
    subject = models.CharField(max_length=150)
    description = models.TextField()
    status = models.CharField(
        max_length=20, choices=SupportTicketStatus.choices, default=SupportTicketStatus.OPEN
    )

    class Meta:
        ordering = ["-created_at"]
