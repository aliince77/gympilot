from django.conf import settings
from django.db import models
from apps.core.models import TimeStampedModel


class RoleChoices(models.TextChoices):
    OWNER = "owner", "Salon Sahibi"
    MANAGER = "manager", "Salon Yöneticisi"
    RECEPTION = "reception", "Resepsiyon"
    ACCOUNTANT = "accountant", "Muhasebe"
    TRAINER = "trainer", "Antrenör / PT"
    GROUP_INSTRUCTOR = "group_instructor", "Grup Eğitmeni"
    MEMBER = "member", "Üye"


class TenantMembership(TimeStampedModel):
    """Links a user to a tenant with a specific role and optional branch scope."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="tenant_memberships",
    )
    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        related_name="tenant_memberships",
    )
    role = models.CharField(max_length=32, choices=RoleChoices.choices)
    branches = models.ManyToManyField(
        "tenants.Branch",
        blank=True,
        related_name="role_assignments",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ("user", "tenant", "role")

    def __str__(self):
        return f"{self.user.username} @ {self.tenant.slug} ({self.role})"
