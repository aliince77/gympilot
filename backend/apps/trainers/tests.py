from datetime import date, timedelta
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from apps.members.models import Member
from apps.rbac.models import RoleChoices, TenantMembership
from apps.tenants.models import Branch, Tenant
from apps.trainers.models import PTPackage, TrainerProfile

User = get_user_model()


@pytest.mark.django_db
def test_pt01_pt_session_booking_conflict_and_cancel_refund():
    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    branch = Branch.objects.create(tenant=tenant, name="Merkez")

    owner = User.objects.create_user(username="owner", password="pw")
    trainer_user = User.objects.create_user(username="pt_coach", password="pw")
    u1 = User.objects.create_user(username="u1", password="pw")
    u2 = User.objects.create_user(username="u2", password="pw")

    TenantMembership.objects.create(user=owner, tenant=tenant, role=RoleChoices.OWNER)
    TenantMembership.objects.create(user=trainer_user, tenant=tenant, role=RoleChoices.TRAINER)
    TenantMembership.objects.create(user=u1, tenant=tenant, role=RoleChoices.MEMBER)
    TenantMembership.objects.create(user=u2, tenant=tenant, role=RoleChoices.MEMBER)

    trainer = TrainerProfile.objects.create(
        tenant=tenant, user=trainer_user, specialties="Hipertrofi"
    )
    m1 = Member.objects.create(tenant=tenant, user=u1, first_name="Ali", last_name="A", phone="5551")
    m2 = Member.objects.create(tenant=tenant, user=u2, first_name="Veli", last_name="B", phone="5552")

    expires = date.today() + timedelta(days=60)
    pkg1 = PTPackage.objects.create(
        tenant=tenant, member=m1, trainer=trainer, total_sessions=5, remaining_sessions=5, expires_at=expires
    )
    pkg2 = PTPackage.objects.create(
        tenant=tenant, member=m2, trainer=trainer, total_sessions=5, remaining_sessions=5, expires_at=expires
    )

    client = APIClient()
    client.force_authenticate(user=u1)
    session_date = (date.today() + timedelta(days=1)).isoformat()

    # 1. u1 books 10:00-11:00 -> remaining_sessions becomes 4
    s1_res = client.post(
        "/api/v1/trainers/pt-sessions/",
        {
            "pt_package_id": str(pkg1.id),
            "branch_id": str(branch.id),
            "session_date": session_date,
            "start_time": "10:00:00",
            "end_time": "11:00:00",
        },
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert s1_res.status_code == 201
    pkg1.refresh_from_db()
    assert pkg1.remaining_sessions == 4

    # 2. u2 tries overlapping 10:30-11:30 with same trainer -> 409 PT_TRAINER_CONFLICT
    client.force_authenticate(user=u2)
    conflict_res = client.post(
        "/api/v1/trainers/pt-sessions/",
        {
            "pt_package_id": str(pkg2.id),
            "branch_id": str(branch.id),
            "session_date": session_date,
            "start_time": "10:30:00",
            "end_time": "11:30:00",
        },
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert conflict_res.status_code == 409
    assert conflict_res.json()["code"] == "PT_TRAINER_CONFLICT"

    # 3. u1 cancels -> remaining_sessions refunded back to 5
    client.force_authenticate(user=u1)
    cancel_res = client.post(
        f"/api/v1/trainers/pt-sessions/{s1_res.json()['id']}/cancel/",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert cancel_res.status_code == 200
    pkg1.refresh_from_db()
    assert pkg1.remaining_sessions == 5


@pytest.mark.django_db
def test_cls01_group_class_enroll_capacity_and_attendance():
    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    branch = Branch.objects.create(tenant=tenant, name="Merkez")

    instructor_user = User.objects.create_user(username="inst", password="pw")
    u1 = User.objects.create_user(username="u1", password="pw")
    u2 = User.objects.create_user(username="u2", password="pw")

    TenantMembership.objects.create(
        user=instructor_user, tenant=tenant, role=RoleChoices.GROUP_INSTRUCTOR
    )
    TenantMembership.objects.create(user=u1, tenant=tenant, role=RoleChoices.MEMBER)
    TenantMembership.objects.create(user=u2, tenant=tenant, role=RoleChoices.MEMBER)

    instructor = TrainerProfile.objects.create(
        tenant=tenant, user=instructor_user, specialties="Pilates"
    )
    m1 = Member.objects.create(tenant=tenant, user=u1, first_name="Ece", last_name="K", phone="5551")
    Member.objects.create(tenant=tenant, user=u2, first_name="Can", last_name="T", phone="5552")

    client = APIClient()
    client.force_authenticate(user=instructor_user)
    cls_res = client.post(
        "/api/v1/trainers/classes/",
        {
            "branch": str(branch.id),
            "instructor": str(instructor.id),
            "title": "Akşam Pilates",
            "class_date": (date.today() + timedelta(days=1)).isoformat(),
            "start_time": "19:00:00",
            "end_time": "20:00:00",
            "max_capacity": 1,
        },
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert cls_res.status_code == 201
    class_id = cls_res.json()["id"]

    # u1 enrolls -> 201
    client.force_authenticate(user=u1)
    assert (
        client.post(
            f"/api/v1/trainers/classes/{class_id}/enroll/",
            HTTP_X_TENANT_ID=str(tenant.id),
        ).status_code
        == 201
    )

    # u2 tries when full -> 409
    client.force_authenticate(user=u2)
    assert (
        client.post(
            f"/api/v1/trainers/classes/{class_id}/enroll/",
            HTTP_X_TENANT_ID=str(tenant.id),
        ).status_code
        == 409
    )

    # Instructor marks u1 as attended
    client.force_authenticate(user=instructor_user)
    att_res = client.post(
        f"/api/v1/trainers/classes/{class_id}/attendance/",
        {"member_id": str(m1.id), "status": "attended"},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert att_res.status_code == 200
    assert att_res.json()["status"] == "attended"
