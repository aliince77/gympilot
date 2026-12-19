from django.db import models
from apps.core.models import TimeStampedModel


class SaasPlanTier(models.TextChoices):
    STARTER = "starter", "Starter"
    PROFESSIONAL = "professional", "Professional"
    BUSINESS = "business", "Business"
    ENTERPRISE = "enterprise", "Enterprise"


class SaasPlan(TimeStampedModel):
    """Platform-level SaaS subscription tier with limits and feature flags."""

    tier = models.CharField(max_length=24, choices=SaasPlanTier.choices, unique=True)
    name = models.CharField(max_length=100)
    max_branches = models.PositiveIntegerField(default=1)
    features = models.JSONField(default=dict, blank=True)

    def __str__(self):
        return self.name


class SubscriptionStatus(models.TextChoices):
    TRIAL = "trial", "Deneme"
    ACTIVE = "active", "Aktif"
    PAST_DUE = "past_due", "Gecikmiş Ödeme"
    CANCELLED = "cancelled", "İptal"


class TenantSubscription(TimeStampedModel):
    """Active SaaS subscription binding a Tenant to a SaasPlan."""

    tenant = models.OneToOneField(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        related_name="subscription",
    )
    plan = models.ForeignKey(
        SaasPlan,
        on_delete=models.PROTECT,
        related_name="subscriptions",
    )
    status = models.CharField(
        max_length=20, choices=SubscriptionStatus.choices, default=SubscriptionStatus.ACTIVE
    )
    current_period_end = models.DateField()
