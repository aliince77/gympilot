from datetime import date, timedelta
from decimal import Decimal
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from apps.members.models import Member
from apps.memberships.models import Membership, MembershipPlan, MembershipStatus
from apps.notifications.models import NotificationLog
from apps.rbac.models import RoleChoices, TenantMembership
from apps.tenants.models import Tenant
from apps.workouts.models import WorkoutProgram
from apps.workouts.tasks import send_workout_and_measurement_reminders_task

User = get_user_model()


@pytest.mark.django_db
def test_wrk01_and_wrk02_program_assignment_and_workout_logging():
    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    trainer = User.objects.create_user(username="trainer", password="pw")
    member_user = User.objects.create_user(username="member", password="pw")
    other_user = User.objects.create_user(username="other", password="pw")

    TenantMembership.objects.create(user=trainer, tenant=tenant, role=RoleChoices.TRAINER)
    TenantMembership.objects.create(user=member_user, tenant=tenant, role=RoleChoices.MEMBER)
    TenantMembership.objects.create(user=other_user, tenant=tenant, role=RoleChoices.MEMBER)

    member = Member.objects.create(
        tenant=tenant, user=member_user, first_name="Ali", last_name="K", phone="5551"
    )
    Member.objects.create(
        tenant=tenant, user=other_user, first_name="Veli", last_name="M", phone="5552"
    )

    client = APIClient()
    client.force_authenticate(user=trainer)

    # 1. Create exercise
    ex_res = client.post(
        "/api/v1/workouts/exercises/",
        {"name": "Bench Press", "muscle_group": "chest", "equipment": "Barbell"},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert ex_res.status_code == 201
    ex_id = ex_res.json()["id"]

    # 2. Assign versioned program to member
    prog_res = client.post(
        "/api/v1/workouts/programs/",
        {
            "member_id": str(member.id),
            "title": "Başlangıç Hipertrofi",
            "start_date": date.today().isoformat(),
            "items": [
                {"exercise_id": ex_id, "day_of_week": 1, "sets": 3, "reps": "12-10-8"}
            ],
        },
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert prog_res.status_code == 201
    assert prog_res.json()["version"] == 1
    prog_id = prog_res.json()["id"]

    # 3. Other member cannot see Ali's program
    client.force_authenticate(user=other_user)
    other_progs = client.get("/api/v1/workouts/programs/", HTTP_X_TENANT_ID=str(tenant.id))
    assert other_progs.status_code == 200
    assert len(other_progs.json()) == 0

    # 4. Member logs workout sets
    client.force_authenticate(user=member_user)
    log_res = client.post(
        "/api/v1/workouts/logs/",
        {
            "program_id": prog_id,
            "logged_date": date.today().isoformat(),
            "notes": "Enerji yüksekti",
            "set_logs": [
                {"exercise_id": ex_id, "set_number": 1, "reps_completed": 12, "weight_kg": "40.00"},
                {"exercise_id": ex_id, "set_number": 2, "reps_completed": 10, "weight_kg": "45.00"},
            ],
        },
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert log_res.status_code == 201
    assert len(log_res.json()["set_logs"]) == 2


@pytest.mark.django_db
def test_prv01_private_progress_measurements_hidden_from_staff():
    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    trainer = User.objects.create_user(username="trainer", password="pw")
    member_user = User.objects.create_user(username="member", password="pw")

    TenantMembership.objects.create(user=trainer, tenant=tenant, role=RoleChoices.TRAINER)
    TenantMembership.objects.create(user=member_user, tenant=tenant, role=RoleChoices.MEMBER)
    Member.objects.create(
        tenant=tenant, user=member_user, first_name="Ayşe", last_name="D", phone="5553"
    )

    client = APIClient()
    client.force_authenticate(user=member_user)

    # Default is_private=True
    res_priv = client.post(
        "/api/v1/workouts/progress/",
        {"measured_date": date.today().isoformat(), "weight_kg": "62.50"},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert res_priv.status_code == 201
    assert res_priv.json()["is_private"] is True

    # Explicit is_private=False
    res_pub = client.post(
        "/api/v1/workouts/progress/",
        {"measured_date": date.today().isoformat(), "weight_kg": "62.00", "is_private": False},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert res_pub.status_code == 201

    # Member sees both (2)
    member_list = client.get("/api/v1/workouts/progress/", HTTP_X_TENANT_ID=str(tenant.id))
    assert member_list.json()["count"] == 2

    # Trainer only sees is_private=False (1)
    client.force_authenticate(user=trainer)
    trainer_list = client.get("/api/v1/workouts/progress/", HTTP_X_TENANT_ID=str(tenant.id))
    assert trainer_list.json()["count"] == 1
    assert trainer_list.json()["results"][0]["weight_kg"] == "62.00"


@pytest.mark.django_db
def test_wrk03_program_and_measurement_reminder_task_deduplication():
    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    member = Member.objects.create(tenant=tenant, first_name="Deniz", last_name="A", phone="5559")
    plan = MembershipPlan.objects.create(
        tenant=tenant, name="Yıllık", duration_days=365, price=Decimal("4000.00")
    )
    today = date.today()
    Membership.objects.create(
        tenant=tenant,
        member=member,
        plan=plan,
        status=MembershipStatus.ACTIVE,
        start_date=today - timedelta(days=35),
        end_date=today + timedelta(days=100),
    )
    WorkoutProgram.objects.create(
        tenant=tenant,
        member=member,
        title="Full Body",
        start_date=today - timedelta(days=28),
        end_date=today + timedelta(days=2),
        is_active=True,
    )

    res1 = send_workout_and_measurement_reminders_task()
    assert res1["program_reminders"] == 1
    assert res1["measurement_reminders"] == 1

    # Second run same day must be deduplicated
    res2 = send_workout_and_measurement_reminders_task()
    assert res2["program_reminders"] == 0
    assert res2["measurement_reminders"] == 0
    assert NotificationLog.objects.filter(tenant=tenant, member=member).count() == 2


@pytest.mark.django_db
def test_pho01_and_prf01_progress_photos_and_profile_update():
    from django.core.files.uploadedfile import SimpleUploadedFile

    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    trainer_u = User.objects.create_user(username="coach", password="pw")
    member_u = User.objects.create_user(username="sporcu", password="pw")
    TenantMembership.objects.create(user=trainer_u, tenant=tenant, role=RoleChoices.TRAINER)
    TenantMembership.objects.create(user=member_u, tenant=tenant, role=RoleChoices.MEMBER)
    Member.objects.create(tenant=tenant, user=member_u, first_name="Ece", last_name="K", phone="5551")

    client = APIClient()
    client.force_authenticate(user=member_u)

    # 1. Member updates own profile
    prof_res = client.put(
        "/api/v1/auth/profile/",
        {"first_name": "Ece", "last_name": "Kaya", "email": "ece@gym.com", "phone": "+905559990000"},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert prof_res.status_code == 200
    assert prof_res.json()["phone"] == "+905559990000"

    # 2. Member uploads a private progress photo (with timestamp)
    img = SimpleUploadedFile("step1.png", b"\x89PNG\r\n\x1a\nfake", content_type="image/png")
    ph_res = client.post(
        "/api/v1/workouts/progress-photos/",
        {"image": img, "caption": "1. Ay Başlangıç", "is_private": "true"},
        format="multipart",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert ph_res.status_code == 201
    assert ph_res.json()["taken_at"] is not None
    assert ph_res.json()["is_private"] is True

    # Trainer cannot see private photo
    client.force_authenticate(user=trainer_u)
    t_list = client.get("/api/v1/workouts/progress-photos/", HTTP_X_TENANT_ID=str(tenant.id))
    assert t_list.json()["count"] == 0
