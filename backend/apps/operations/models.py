from django.conf import settings
from django.db import models
from django.db.models import Q
from apps.core.models import TenantScopedModel


class StaffShift(TenantScopedModel):
    """Scheduled staff shift for a branch."""

    branch = models.ForeignKey(
        "tenants.Branch",
        on_delete=models.CASCADE,
        related_name="staff_shifts",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="staff_shifts",
    )
    shift_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    role_label = models.CharField(max_length=64, blank=True, default="")
    notes = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        ordering = ["shift_date", "start_time"]


class EquipmentStatus(models.TextChoices):
    ACTIVE = "active", "Aktif"
    MAINTENANCE = "maintenance", "Bakımda"
    OUT_OF_ORDER = "out_of_order", "Arızalı"


class EquipmentAsset(TenantScopedModel):
    """Gym equipment inventory item."""

    branch = models.ForeignKey(
        "tenants.Branch",
        on_delete=models.CASCADE,
        related_name="equipment_assets",
    )
    name = models.CharField(max_length=120)
    brand_model = models.CharField(max_length=120, blank=True, default="")
    serial_number = models.CharField(max_length=80, blank=True, default="")
    status = models.CharField(
        max_length=20, choices=EquipmentStatus.choices, default=EquipmentStatus.ACTIVE
    )
    last_maintenance_date = models.DateField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "serial_number"],
                condition=Q(serial_number__gt=""),
                name="uniq_equipment_serial_per_tenant",
            )
        ]


class MaintenanceStatus(models.TextChoices):
    OPEN = "open", "Açık"
    IN_PROGRESS = "in_progress", "İşlemde"
    RESOLVED = "resolved", "Çözüldü"
    CLOSED = "closed", "Kapatıldı"


class MaintenanceTicket(TenantScopedModel):
    """Equipment issue or maintenance work order."""

    equipment = models.ForeignKey(
        EquipmentAsset,
        on_delete=models.CASCADE,
        related_name="maintenance_tickets",
    )
    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="reported_maintenance_tickets",
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_maintenance_tickets",
    )
    description = models.TextField()
    status = models.CharField(
        max_length=20, choices=MaintenanceStatus.choices, default=MaintenanceStatus.OPEN
    )

    class Meta:
        ordering = ["-created_at"]


class LockerStatus(models.TextChoices):
    AVAILABLE = "available", "Boş"
    ASSIGNED = "assigned", "Zimmetli"
    MAINTENANCE = "maintenance", "Bakımda"


class Locker(TenantScopedModel):
    """Gym locker inventory and member assignment."""

    branch = models.ForeignKey(
        "tenants.Branch",
        on_delete=models.CASCADE,
        related_name="lockers",
    )
    locker_number = models.CharField(max_length=20)
    status = models.CharField(
        max_length=20, choices=LockerStatus.choices, default=LockerStatus.AVAILABLE
    )
    assigned_member = models.ForeignKey(
        "members.Member",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_lockers",
    )
    assigned_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["locker_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["branch", "locker_number"],
                name="uniq_locker_per_branch",
            )
        ]
