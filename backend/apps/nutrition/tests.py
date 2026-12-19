from datetime import date
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from apps.members.models import Member
from apps.rbac.models import RoleChoices, TenantMembership
from apps.tenants.models import Tenant
from apps.workouts.models import Exercise, MuscleGroup, WorkoutProgram, WorkoutProgramItem

User = get_user_model()


@pytest.mark.django_db
def test_nut01_and_nut02_personalized_diet_allergen_filter_and_privacy():
    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    trainer = User.objects.create_user(username="trainer", password="pw")
    member_user = User.objects.create_user(username="member", password="pw")
    TenantMembership.objects.create(user=trainer, tenant=tenant, role=RoleChoices.TRAINER)
    TenantMembership.objects.create(user=member_user, tenant=tenant, role=RoleChoices.MEMBER)
    Member.objects.create(tenant=tenant, user=member_user, first_name="Ayşe", last_name="D", phone="5551")

    client = APIClient()
    client.force_authenticate(user=member_user)

    # Generate Vegan plan with "fıstık" allergy (private by default)
    gen_res = client.post(
        "/api/v1/nutrition/generate/",
        {
            "age": 26,
            "gender": "female",
            "height_cm": 168,
            "weight_kg": "60.00",
            "goal": "fat_loss",
            "activity_level": "moderate",
            "diet_preference": "vegan",
            "allergies": "fıstık",
        },
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert gen_res.status_code == 201
    data = gen_res.json()
    assert data["daily_calories"] >= 1200
    assert data["protein_g"] > 0
    assert len(data["meals"]) == 4
    # Ensure allergen "fıstık" was substituted out and YouTube links exist
    for meal in data["meals"]:
        assert "fıstık" not in meal["name"].lower()
        assert meal["youtube_url"].startswith("https://www.youtube.com/results?")

    # Trainer cannot see private diet plan
    client.force_authenticate(user=trainer)
    trainer_plans = client.get("/api/v1/nutrition/plans/", HTTP_X_TENANT_ID=str(tenant.id))
    assert trainer_plans.status_code == 200
    assert len(trainer_plans.json()) == 0


@pytest.mark.django_db
def test_nut03_workout_aware_meal_suggestion_and_ai_coach():
    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    member_user = User.objects.create_user(username="member", password="pw")
    TenantMembership.objects.create(user=member_user, tenant=tenant, role=RoleChoices.MEMBER)
    member = Member.objects.create(
        tenant=tenant, user=member_user, first_name="Can", last_name="Y", phone="5552"
    )

    today = date.today()
    ex = Exercise.objects.create(tenant=tenant, name="Barbell Squat", muscle_group=MuscleGroup.LEGS)
    prog = WorkoutProgram.objects.create(
        tenant=tenant, member=member, title="Bacak & Güç", start_date=today
    )
    WorkoutProgramItem.objects.create(
        tenant=tenant, program=prog, exercise=ex, day_of_week=today.isoweekday(), sets=4, reps="8"
    )

    client = APIClient()
    client.force_authenticate(user=member_user)

    # 1. Suggest breakfast & dinner aware of today's "Bacak & Güç" workout
    b_res = client.post(
        "/api/v1/nutrition/suggest-meal/",
        {"meal_slot": "Kahvaltı"},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert b_res.status_code == 200
    assert b_res.json()["meal_slot"] == "Kahvaltı"
    assert b_res.json()["suggestions"][0]["youtube_url"].startswith("https://www.youtube.com/results?")

    sug_res = client.post(
        "/api/v1/nutrition/suggest-meal/",
        {"meal_slot": "Akşam"},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert sug_res.status_code == 200
    assert sug_res.json()["is_training_day"] is True
    assert "Bacak & Güç" in sug_res.json()["context_note"]
    assert len(sug_res.json()["suggestions"]) >= 2

    # 2. Ask AI Coach "Bu öğlen ne yesem?"
    ai_res = client.post(
        "/api/v1/analytics/ai-coach/",
        {"question": "Bu öğlen ne yesem?"},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert ai_res.status_code == 200
    assert "Öğle önerilerim" in ai_res.json()["answer"]
    assert "NutritionEngine" in ai_res.json()["sources"][0]


@pytest.mark.django_db
def test_nut04_dynamic_combinations_and_select_meal_updates_plan():
    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    member_user = User.objects.create_user(username="member", password="pw")
    TenantMembership.objects.create(user=member_user, tenant=tenant, role=RoleChoices.MEMBER)
    Member.objects.create(tenant=tenant, user=member_user, first_name="Ece", last_name="K", phone="5553")

    client = APIClient()
    client.force_authenticate(user=member_user)

    # First click -> 2 breakfast combinations
    res1 = client.post(
        "/api/v1/nutrition/suggest-meal/",
        {"meal_slot": "Kahvaltı"},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert res1.status_code == 200
    names1 = [s["name"] for s in res1.json()["suggestions"]]
    assert len(names1) == 2

    # Second click passing exclude_names -> returns different combinations
    res2 = client.post(
        "/api/v1/nutrition/suggest-meal/",
        {"meal_slot": "Kahvaltı", "exclude_names": names1},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert res2.status_code == 200
    names2 = [s["name"] for s in res2.json()["suggestions"]]
    assert set(names1).isdisjoint(set(names2))

    # Member selects one of the combinations -> saved into active DietPlan
    chosen = res2.json()["suggestions"][0]
    sel_res = client.post(
        "/api/v1/nutrition/select-meal/",
        {
            "meal_slot": "Kahvaltı",
            "meal_name": chosen["name"],
            "estimated_calories": chosen["estimated_calories"],
        },
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert sel_res.status_code == 200
    breakfast_slot = next(m for m in sel_res.json()["meals"] if m["slot"] == "Kahvaltı")
    assert breakfast_slot["name"] == chosen["name"]
