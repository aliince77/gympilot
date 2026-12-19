from django.conf import settings
from django.db import models
from django.db.models import Q
from apps.core.models import TenantScopedModel


class TrainerProfile(TenantScopedModel):
    """Coach / Personal Trainer / Group Instructor profile within a tenant."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="trainer_profiles",
    )
    specialties = models.CharField(max_length=255, blank=True, default="")
    bio = models.TextField(blank=True, default="")
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "user"],
                name="uniq_trainer_per_tenant",
            )
        ]


class PTPackage(TenantScopedModel):
    """Member's Personal Training session balance package."""

    member = models.ForeignKey(
        "members.Member",
        on_delete=models.CASCADE,
        related_name="pt_packages",
    )
    trainer = models.ForeignKey(
        TrainerProfile,
        on_delete=models.PROTECT,
        related_name="pt_packages",
    )
    total_sessions = models.PositiveIntegerField()
    remaining_sessions = models.PositiveIntegerField()
    expires_at = models.DateField()


class PTSessionStatus(models.TextChoices):
    SCHEDULED = "scheduled", "Planlandı"
    COMPLETED = "completed", "Tamamlandı"
    CANCELLED = "cancelled", "İptal Edildi"
    NO_SHOW = "no_show", "Gelmedi"


class PTSession(TenantScopedModel):
    """One-on-one Personal Training session booking."""

    pt_package = models.ForeignKey(
        PTPackage,
        on_delete=models.PROTECT,
        related_name="sessions",
    )
    trainer = models.ForeignKey(
        TrainerProfile,
        on_delete=models.PROTECT,
        related_name="pt_sessions",
    )
    member = models.ForeignKey(
        "members.Member",
        on_delete=models.CASCADE,
        related_name="pt_sessions",
    )
    branch = models.ForeignKey(
        "tenants.Branch",
        on_delete=models.CASCADE,
        related_name="pt_sessions",
    )
    session_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    status = models.CharField(
        max_length=20, choices=PTSessionStatus.choices, default=PTSessionStatus.SCHEDULED
    )


class GroupClassSession(TenantScopedModel):
    """Scheduled group fitness class with capacity."""

    branch = models.ForeignKey(
        "tenants.Branch",
        on_delete=models.CASCADE,
        related_name="group_classes",
    )
    instructor = models.ForeignKey(
        TrainerProfile,
        on_delete=models.PROTECT,
        related_name="group_classes",
    )
    title = models.CharField(max_length=150)
    class_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    max_capacity = models.PositiveIntegerField()
    enrolled_count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["class_date", "start_time"]


class ClassAttendanceStatus(models.TextChoices):
    ENROLLED = "enrolled", "Kayıtlı"
    ATTENDED = "attended", "Katıldı"
    ABSENT = "absent", "Katılmadı"
    CANCELLED = "cancelled", "İptal"


class GroupClassAttendance(TenantScopedModel):
    """Member enrollment and instructor attendance record for a group class."""

    class_session = models.ForeignKey(
        GroupClassSession,
        on_delete=models.CASCADE,
        related_name="attendances",
    )
    member = models.ForeignKey(
        "members.Member",
        on_delete=models.CASCADE,
        related_name="class_attendances",
    )
    status = models.CharField(
        max_length=20,
        choices=ClassAttendanceStatus.choices,
        default=ClassAttendanceStatus.ENROLLED,
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["class_session", "member"],
                condition=Q(status__in=["enrolled", "attended"]),
                name="uniq_active_class_enrollment",
            )
        ]
