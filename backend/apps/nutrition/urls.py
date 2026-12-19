from django.urls import path
from .views import (
    DietPlanListView,
    GenerateDietPlanView,
    NutritionProfileView,
    SelectMealView,
    SuggestMealView,
)

urlpatterns = [
    path("profile/", NutritionProfileView.as_view(), name="nutrition-profile"),
    path("generate/", GenerateDietPlanView.as_view(), name="nutrition-generate"),
    path("plans/", DietPlanListView.as_view(), name="nutrition-plans"),
    path("suggest-meal/", SuggestMealView.as_view(), name="nutrition-suggest-meal"),
    path("select-meal/", SelectMealView.as_view(), name="nutrition-select-meal"),
]
