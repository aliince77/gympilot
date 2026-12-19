from django.conf import settings
from django.db import models
from django.db.models import Q
from apps.core.models import TenantScopedModel


class Member(TenantScopedModel):
    """Gym member profile scoped to a tenant."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="member_profiles",
    )
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=32)
    email = models.EmailField(blank=True, default="")
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "phone"],
                name="uniq_member_phone_per_tenant",
            ),
            models.UniqueConstraint(
                fields=["tenant", "email"],
                condition=Q(email__gt=""),
                name="uniq_member_email_per_tenant",
            ),
        ]

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.phone})"
