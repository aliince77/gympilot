import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from rest_framework.test import APIClient
from apps.audit.models import AuditLog
from apps.booking.models import TimeSlot
from apps.rbac.models import RoleChoices, TenantMembership
from apps.tenants.models import Tenant

User = get_user_model()


@pytest.mark.django_db
def test_seed_demo_is_idempotent_and_creates_slots():
    call_command("seed_demo")
    call_command("seed_demo")  # Second run must not fail or duplicate

    tenant = Tenant.objects.get(slug="demo-club")
    assert TimeSlot.objects.filter(tenant=tenant).count() >= 4
    assert User.objects.filter(username="owner_demo").exists()
    assert User.objects.filter(username="member_demo").exists()


@pytest.mark.django_db
def test_audit_log_endpoint_owner_only_and_records_qr_replay():
    call_command("seed_demo")
    tenant = Tenant.objects.get(slug="demo-club")
    owner = User.objects.get(username="owner_demo")
    member = User.objects.get(username="member_demo")

    client = APIClient()

    # Member cannot read audit logs -> 403
    client.force_authenticate(user=member)
    assert client.get("/api/v1/audit/", HTTP_X_TENANT_ID=str(tenant.id)).status_code == 403

    # Member generates QR, Reception/Owner tries invalid replay
    qr_res = client.post("/api/v1/attendance/qr-token/", HTTP_X_TENANT_ID=str(tenant.id))
    assert qr_res.status_code == 201
    branch_id = str(tenant.tenants_branch_set.first().id)

    client.force_authenticate(user=owner)
    assert (
        client.post(
            "/api/v1/attendance/check-in/",
            {"branch_id": branch_id, "qr_token": "invalid-nonce"},
            format="json",
            HTTP_X_TENANT_ID=str(tenant.id),
        ).status_code
        == 403
    )

    audit_res = client.get("/api/v1/audit/", HTTP_X_TENANT_ID=str(tenant.id))
    assert audit_res.status_code == 200
    actions = [row["action"] for row in audit_res.json()["results"]]
    assert "access.qr_replay_attempt" in actions
    assert AuditLog.objects.filter(tenant=tenant).count() >= 1
