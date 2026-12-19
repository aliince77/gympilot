from django.db import models
from apps.core.models import TenantScopedModel, TimeStampedModel


class Tenant(TimeStampedModel):
    """Represents a gym business (SaaS tenant)."""

    name = models.CharField(max_length=150)
    slug = models.SlugField(unique=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class Branch(TenantScopedModel):
    """Represents a physical gym branch belonging to a tenant."""

    name = models.CharField(max_length=150)
    max_capacity = models.PositiveIntegerField(default=100)
    auto_checkout_minutes = models.PositiveIntegerField(default=120)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ("tenant", "name")

    def __str__(self):
        return f"{self.tenant.name} - {self.name}"
