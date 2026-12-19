from rest_framework import serializers
from .models import DietPlan, MemberNutritionProfile


class MemberNutritionProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = MemberNutritionProfile
        fields = [
            "id",
            "age",
            "gender",
            "height_cm",
            "weight_kg",
            "goal",
            "activity_level",
            "diet_preference",
            "allergies",
            "is_private",
        ]


class DietPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = DietPlan
        fields = [
            "id",
            "title",
            "daily_calories",
            "protein_g",
            "carbs_g",
            "fat_g",
            "water_liters",
            "meals",
            "disclaimer",
            "is_active",
            "created_at",
        ]


class SuggestMealSerializer(serializers.Serializer):
    meal_slot = serializers.ChoiceField(choices=["Kahvaltı", "Öğle", "Akşam"], default="Akşam")
    exclude_names = serializers.ListField(
        child=serializers.CharField(max_length=255),
        required=False,
        default=list,
    )


class SelectMealSerializer(serializers.Serializer):
    meal_slot = serializers.ChoiceField(choices=["Kahvaltı", "Öğle", "Akşam"])
    meal_name = serializers.CharField(max_length=255)
    estimated_calories = serializers.IntegerField(min_value=50, required=False, allow_null=True)
