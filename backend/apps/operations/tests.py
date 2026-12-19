from datetime import date, timedelta
from decimal import Decimal
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from apps.attendance.models import TurnstileDevice
from apps.members.models import Member
from apps.memberships.models import Membership, MembershipPlan, MembershipStatus
from apps.operations.models import EquipmentAsset, EquipmentStatus, LockerStatus
from apps.rbac.models import RoleChoices, TenantMembership
from apps.tenants.models import Branch, Tenant

User = get_user_model()


@pytest.mark.django_db
def test_ops01_staff_shift_overlap_prevented():
    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    branch = Branch.objects.create(tenant=tenant, name="Merkez")
    manager = User.objects.create_user(username="mgr", password="pw")
    staff = User.objects.create_user(username="rec", password="pw")
    TenantMembership.objects.create(user=manager, tenant=tenant, role=RoleChoices.MANAGER)
    TenantMembership.objects.create(user=staff, tenant=tenant, role=RoleChoices.RECEPTION)

    client = APIClient()
    client.force_authenticate(user=manager)
    shift_date = date.today().isoformat()

    assert (
        client.post(
            "/api/v1/operations/shifts/",
            {
                "branch": str(branch.id),
                "user": staff.id,
                "shift_date": shift_date,
                "start_time": "09:00:00",
                "end_time": "17:00:00",
                "role_label": "Sabah Resepsiyon",
            },
            format="json",
            HTTP_X_TENANT_ID=str(tenant.id),
        ).status_code
        == 201
    )

    overlap_res = client.post(
        "/api/v1/operations/shifts/",
        {
            "branch": str(branch.id),
            "user": staff.id,
            "shift_date": shift_date,
            "start_time": "16:00:00",
            "end_time": "21:00:00",
        },
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert overlap_res.status_code == 409
    assert overlap_res.json()["code"] == "SHIFT_CONFLICT"


@pytest.mark.django_db
def test_ops02_equipment_issue_reported_by_member_and_resolved():
    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    branch = Branch.objects.create(tenant=tenant, name="Merkez")
    manager = User.objects.create_user(username="mgr", password="pw")
    member_user = User.objects.create_user(username="m1", password="pw")
    TenantMembership.objects.create(user=manager, tenant=tenant, role=RoleChoices.MANAGER)
    TenantMembership.objects.create(user=member_user, tenant=tenant, role=RoleChoices.MEMBER)

    treadmill = EquipmentAsset.objects.create(
        tenant=tenant, branch=branch, name="Koşu Bandı #1", serial_number="KB-001"
    )

    client = APIClient()
    client.force_authenticate(user=member_user)
    ticket_res = client.post(
        "/api/v1/operations/maintenance-tickets/",
        {"equipment": str(treadmill.id), "description": "Bant kayıyor"},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert ticket_res.status_code == 201
    treadmill.refresh_from_db()
    assert treadmill.status == EquipmentStatus.OUT_OF_ORDER

    client.force_authenticate(user=manager)
    res_update = client.patch(
        f"/api/v1/operations/maintenance-tickets/{ticket_res.json()['id']}/",
        {"status": "resolved"},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert res_update.status_code == 200
    treadmill.refresh_from_db()
    assert treadmill.status == EquipmentStatus.ACTIVE


@pytest.mark.django_db
def test_crm01_lead_funnel_and_support_ticket_isolation():
    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    reception = User.objects.create_user(username="rec", password="pw")
    m1 = User.objects.create_user(username="m1", password="pw")
    m2 = User.objects.create_user(username="m2", password="pw")
    TenantMembership.objects.create(user=reception, tenant=tenant, role=RoleChoices.RECEPTION)
    TenantMembership.objects.create(user=m1, tenant=tenant, role=RoleChoices.MEMBER)
    TenantMembership.objects.create(user=m2, tenant=tenant, role=RoleChoices.MEMBER)

    client = APIClient()
    client.force_authenticate(user=reception)
    lead_res = client.post(
        "/api/v1/crm/leads/",
        {"full_name": "Emre Aydın", "phone": "5557778899", "marketing_consent": True},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert lead_res.status_code == 201
    assert lead_res.json()["stage"] == "new"

    patch_res = client.patch(
        f"/api/v1/crm/leads/{lead_res.json()['id']}/",
        {"stage": "converted"},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["stage"] == "converted"

    # m1 creates support ticket; m2 cannot see it
    client.force_authenticate(user=m1)
    t_res = client.post(
        "/api/v1/crm/support-tickets/",
        {"subject": "Dolap kilidi", "description": "14 nolu dolap açılmıyor"},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert t_res.status_code == 201

    client.force_authenticate(user=m2)
    m2_tickets = client.get("/api/v1/crm/support-tickets/", HTTP_X_TENANT_ID=str(tenant.id))
    assert m2_tickets.json()["count"] == 0


@pytest.mark.django_db
def test_trn01_and_lck01_turnstile_scan_and_locker_assignment():
    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    branch = Branch.objects.create(tenant=tenant, name="Merkez")
    reception = User.objects.create_user(username="rec", password="pw")
    m_user = User.objects.create_user(username="m1", password="pw")
    TenantMembership.objects.create(user=reception, tenant=tenant, role=RoleChoices.RECEPTION)
    TenantMembership.objects.create(user=m_user, tenant=tenant, role=RoleChoices.MEMBER)

    member = Member.objects.create(tenant=tenant, user=m_user, first_name="Ali", last_name="K", phone="5551")
    plan = MembershipPlan.objects.create(tenant=tenant, name="Aylık", duration_days=30, price=Decimal("500"))
    today = date.today()
    Membership.objects.create(
        tenant=tenant,
        member=member,
        plan=plan,
        branch=branch,
        status=MembershipStatus.ACTIVE,
        start_date=today,
        end_date=today + timedelta(days=30),
    )

    TurnstileDevice.objects.create(
        tenant=tenant, branch=branch, name="Ana Giriş Turnike", device_key="gate-secret-1"
    )

    client = APIClient()

    # 1. Invalid turnstile key -> 403
    bad_gate = client.post(
        "/api/v1/attendance/turnstile/scan/",
        {"qr_token": "anything"},
        format="json",
        HTTP_X_TURNSTILE_KEY="wrong-key",
    )
    assert bad_gate.status_code == 403
    assert bad_gate.json()["code"] == "INVALID_TURNSTILE_KEY"

    # 2. Member generates QR, turnstile opens gate (in) then opens gate (out)
    client.force_authenticate(user=m_user)
    qr_in = client.post("/api/v1/attendance/qr-token/", HTTP_X_TENANT_ID=str(tenant.id)).json()["qr_token"]

    client.force_authenticate(user=None)
    gate_in = client.post(
        "/api/v1/attendance/turnstile/scan/",
        {"qr_token": qr_in, "action": "in"},
        format="json",
        HTTP_X_TURNSTILE_KEY="gate-secret-1",
    )
    assert gate_in.status_code == 200
    assert gate_in.json()["open_gate"] is True

    client.force_authenticate(user=m_user)
    qr_out = client.post("/api/v1/attendance/qr-token/", HTTP_X_TENANT_ID=str(tenant.id)).json()["qr_token"]
    client.force_authenticate(user=None)
    gate_out = client.post(
        "/api/v1/attendance/turnstile/scan/",
        {"qr_token": qr_out, "action": "out"},
        format="json",
        HTTP_X_TURNSTILE_KEY="gate-secret-1",
    )
    assert gate_out.status_code == 200
    assert gate_out.json()["action"] == "out"

    # 3. Locker create, assign, conflict (409), release
    client.force_authenticate(user=reception)
    lck_res = client.post(
        "/api/v1/operations/lockers/",
        {"branch": str(branch.id), "locker_number": "D-101"},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert lck_res.status_code == 201
    locker_id = lck_res.json()["id"]

    assign_res = client.post(
        f"/api/v1/operations/lockers/{locker_id}/assign/",
        {"member_id": str(member.id)},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert assign_res.status_code == 200
    assert assign_res.json()["status"] == LockerStatus.ASSIGNED

    conflict_res = client.post(
        f"/api/v1/operations/lockers/{locker_id}/assign/",
        {"member_id": str(member.id)},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert conflict_res.status_code == 409
    assert conflict_res.json()["code"] == "LOCKER_NOT_AVAILABLE"

    rel_res = client.post(
        f"/api/v1/operations/lockers/{locker_id}/release/",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert rel_res.status_code == 200
    assert rel_res.json()["status"] == LockerStatus.AVAILABLE
