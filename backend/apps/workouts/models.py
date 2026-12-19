from django.db import models
from django.utils import timezone
from apps.core.models import TenantScopedModel


class MuscleGroup(models.TextChoices):
    CHEST = "chest", "Göğüs"
    BACK = "back", "Sırt"
    LEGS = "legs", "Bacak"
    SHOULDERS = "shoulders", "Omuz"
    ARMS = "arms", "Kol"
    CORE = "core", "Karın"
    CARDIO = "cardio", "Kardiyo"
    FULL_BODY = "full_body", "Tüm Vücut"


class DifficultyLevel(models.TextChoices):
    BEGINNER = "beginner", "Başlangıç"
    INTERMEDIATE = "intermediate", "Orta"
    ADVANCED = "advanced", "İleri"


class Exercise(TenantScopedModel):
    """Tenant-scoped exercise library item."""

    name = models.CharField(max_length=120)
    muscle_group = models.CharField(max_length=24, choices=MuscleGroup.choices)
    equipment = models.CharField(max_length=80, blank=True, default="")
    difficulty = models.CharField(
        max_length=20, choices=DifficultyLevel.choices, default=DifficultyLevel.BEGINNER
    )
    safety_notes = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "name"],
                name="uniq_exercise_name_per_tenant",
            )
        ]


class WorkoutProgram(TenantScopedModel):
    """Assigned training program for a member."""

    member = models.ForeignKey(
        "members.Member",
        on_delete=models.CASCADE,
        related_name="workout_programs",
    )
    title = models.CharField(max_length=150)
    version = models.PositiveIntegerField(default=1)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-created_at"]


class WorkoutProgramItem(TenantScopedModel):
    """Single exercise prescription inside a WorkoutProgram."""

    program = models.ForeignKey(
        WorkoutProgram,
        on_delete=models.CASCADE,
        related_name="items",
    )
    exercise = models.ForeignKey(
        Exercise,
        on_delete=models.PROTECT,
        related_name="program_items",
    )
    day_of_week = models.PositiveSmallIntegerField()  # 1=Mon .. 7=Sun
    sets = models.PositiveSmallIntegerField(default=3)
    reps = models.CharField(max_length=32, default="10-12")
    rest_seconds = models.PositiveIntegerField(default=60)
    order = models.PositiveSmallIntegerField(default=1)

    class Meta:
        ordering = ["day_of_week", "order"]


class WorkoutLog(TenantScopedModel):
    """Daily workout session log recorded by a member."""

    member = models.ForeignKey(
        "members.Member",
        on_delete=models.CASCADE,
        related_name="workout_logs",
    )
    program = models.ForeignKey(
        WorkoutProgram,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="logs",
    )
    logged_date = models.DateField()
    notes = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-logged_date", "-created_at"]


class WorkoutSetLog(TenantScopedModel):
    """Set-level performance record inside a WorkoutLog."""

    workout_log = models.ForeignKey(
        WorkoutLog,
        on_delete=models.CASCADE,
        related_name="set_logs",
    )
    exercise = models.ForeignKey(
        Exercise,
        on_delete=models.PROTECT,
        related_name="set_logs",
    )
    set_number = models.PositiveSmallIntegerField()
    reps_completed = models.PositiveIntegerField()
    weight_kg = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    rpe = models.PositiveSmallIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["set_number"]


class ProgressMeasurement(TenantScopedModel):
    """Member body/progress measurement; private by default (KVKK)."""

    member = models.ForeignKey(
        "members.Member",
        on_delete=models.CASCADE,
        related_name="progress_measurements",
    )
    measured_date = models.DateField()
    weight_kg = models.DecimalField(max_digits=5, decimal_places=2)
    body_fat_pct = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True)
    notes = models.CharField(max_length=255, blank=True, default="")
    is_private = models.BooleanField(default=True)

    class Meta:
        ordering = ["-measured_date", "-created_at"]


class ProgressPhoto(TenantScopedModel):
    """Step-by-step member progress photo with exact timestamp; private by default."""

    member = models.ForeignKey(
        "members.Member",
        on_delete=models.CASCADE,
        related_name="progress_photos",
    )
    image = models.FileField(upload_to="progress_photos/%Y/%m/")
    caption = models.CharField(max_length=255, blank=True, default="")
    taken_at = models.DateTimeField(default=timezone.now)
    is_private = models.BooleanField(default=True)

    class Meta:
        ordering = ["-taken_at", "-created_at"]
