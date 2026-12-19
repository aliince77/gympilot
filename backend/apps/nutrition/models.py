from django.db import models
from apps.core.models import TenantScopedModel


class NutritionGoal(models.TextChoices):
    FAT_LOSS = "fat_loss", "Yağ Yakımı"
    MUSCLE_GAIN = "muscle_gain", "Kas Gelişimi"
    MAINTENANCE = "maintenance", "Form Koruma"
    PERFORMANCE = "performance", "Performans"


class ActivityLevel(models.TextChoices):
    SEDENTARY = "sedentary", "Hareketsiz"
    LIGHT = "light", "Hafif Aktif (1-2 gün)"
    MODERATE = "moderate", "Orta Aktif (3-4 gün)"
    ACTIVE = "active", "Çok Aktif (5-6 gün)"
    ATHLETE = "athlete", "Sporcu (Çift Antrenman)"


class DietPreference(models.TextChoices):
    STANDARD = "standard", "Standart"
    HIGH_PROTEIN = "high_protein", "Yüksek Protein"
    VEGETARIAN = "vegetarian", "Vejetaryen"
    VEGAN = "vegan", "Vegan"
    LOW_CARB = "low_carb", "Düşük Karbonhidrat"


class GenderChoices(models.TextChoices):
    MALE = "male", "Erkek"
    FEMALE = "female", "Kadın"


class MemberNutritionProfile(TenantScopedModel):
    """Member's personal nutrition parameters; private by default (KVKK)."""

    member = models.OneToOneField(
        "members.Member",
        on_delete=models.CASCADE,
        related_name="nutrition_profile",
    )
    age = models.PositiveSmallIntegerField(default=28)
    gender = models.CharField(
        max_length=10, choices=GenderChoices.choices, default=GenderChoices.MALE
    )
    height_cm = models.PositiveSmallIntegerField(default=175)
    weight_kg = models.DecimalField(max_digits=5, decimal_places=2, default=75)
    goal = models.CharField(
        max_length=20, choices=NutritionGoal.choices, default=NutritionGoal.MAINTENANCE
    )
    activity_level = models.CharField(
        max_length=20, choices=ActivityLevel.choices, default=ActivityLevel.MODERATE
    )
    diet_preference = models.CharField(
        max_length=20, choices=DietPreference.choices, default=DietPreference.STANDARD
    )
    allergies = models.CharField(max_length=255, blank=True, default="")
    is_private = models.BooleanField(default=True)


class DietPlan(TenantScopedModel):
    """Generated personalized daily macro & meal plan for a member."""

    member = models.ForeignKey(
        "members.Member",
        on_delete=models.CASCADE,
        related_name="diet_plans",
    )
    title = models.CharField(max_length=150)
    daily_calories = models.PositiveIntegerField()
    protein_g = models.PositiveIntegerField()
    carbs_g = models.PositiveIntegerField()
    fat_g = models.PositiveIntegerField()
    water_liters = models.DecimalField(max_digits=3, decimal_places=1)
    meals = models.JSONField(default=list)
    disclaimer = models.CharField(
        max_length=255,
        default="Bu plan genel fitness hedefleri içindir; tıbbi beslenme tedavisi yerine geçmez.",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-created_at"]
