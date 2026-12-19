import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from apps.rbac.models import RoleChoices, TenantMembership
from apps.tenants.models import Branch, Tenant

User = get_user_model()


@pytest.mark.django_db
def test_sec01_cross_tenant_isolation():
    tenant_a = Tenant.objects.create(name="Salon A", slug="salon-a")
    tenant_b = Tenant.objects.create(name="Salon B", slug="salon-b")
    branch_b = Branch.objects.create(tenant=tenant_b, name="B Merkez")

    user_a = User.objects.create_user(username="owner_a", password="secret")
    TenantMembership.objects.create(user=user_a, tenant=tenant_a, role=RoleChoices.OWNER)

    client = APIClient()
    client.force_authenticate(user=user_a)

    # Tenant A user tries to access Tenant B via header -> 403
    res_header = client.get("/api/v1/branches/", HTTP_X_TENANT_ID=str(tenant_b.id))
    assert res_header.status_code == 403

    # Tenant A user tries to PATCH Tenant B's branch under Tenant A header -> 404
    res_obj = client.patch(
        f"/api/v1/branches/{branch_b.id}/",
        {"name": "Hacked"},
        format="json",
        HTTP_X_TENANT_ID=str(tenant_a.id),
    )
    assert res_obj.status_code == 404


@pytest.mark.django_db
def test_sec02_super_admin_denied_tenant_operational_data():
    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    super_admin = User.objects.create_superuser(
        username="superadmin", email="sa@gympilot.local", password="secret"
    )

    client = APIClient()
    client.force_authenticate(user=super_admin)

    res = client.get("/api/v1/branches/", HTTP_X_TENANT_ID=str(tenant.id))
    assert res.status_code == 403


@pytest.mark.django_db
def test_auth01_jwt_login_and_me_multi_tenant_roles():
    tenant_a = Tenant.objects.create(name="Salon A", slug="salon-a")
    tenant_b = Tenant.objects.create(name="Salon B", slug="salon-b")
    user = User.objects.create_user(username="multiuser", password="strongpassword123")

    TenantMembership.objects.create(user=user, tenant=tenant_a, role=RoleChoices.OWNER)
    TenantMembership.objects.create(user=user, tenant=tenant_b, role=RoleChoices.MEMBER)

    client = APIClient()
    login_res = client.post(
        "/api/v1/auth/login/",
        {"username": "multiuser", "password": "strongpassword123"},
        format="json",
    )
    assert login_res.status_code == 200
    access = login_res.json()["access"]

    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    me_res = client.get("/api/v1/auth/me/")
    assert me_res.status_code == 200
    roles_by_slug = {t["tenant_slug"]: t["role"] for t in me_res.json()["tenants"]}
    assert roles_by_slug == {"salon-a": "owner", "salon-b": "member"}


@pytest.mark.django_db
def test_branch01_owner_manager_member_permissions():
    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    branch_1 = Branch.objects.create(tenant=tenant, name="Şube 1", max_capacity=80)
    branch_2 = Branch.objects.create(tenant=tenant, name="Şube 2", max_capacity=120)

    owner = User.objects.create_user(username="owner", password="pw")
    manager = User.objects.create_user(username="manager", password="pw")
    member = User.objects.create_user(username="member", password="pw")

    TenantMembership.objects.create(user=owner, tenant=tenant, role=RoleChoices.OWNER)
    mgr_assignment = TenantMembership.objects.create(
        user=manager, tenant=tenant, role=RoleChoices.MANAGER
    )
    mgr_assignment.branches.add(branch_1)
    TenantMembership.objects.create(user=member, tenant=tenant, role=RoleChoices.MEMBER)

    client = APIClient()

    # Member can list, cannot create
    client.force_authenticate(user=member)
    assert client.get("/api/v1/branches/", HTTP_X_TENANT_ID=str(tenant.id)).status_code == 200
    assert (
        client.post(
            "/api/v1/branches/",
            {"name": "Şube 3"},
            format="json",
            HTTP_X_TENANT_ID=str(tenant.id),
        ).status_code
        == 403
    )

    # Manager can update assigned branch_1, denied on unassigned branch_2
    client.force_authenticate(user=manager)
    assert (
        client.patch(
            f"/api/v1/branches/{branch_1.id}/",
            {"max_capacity": 90},
            format="json",
            HTTP_X_TENANT_ID=str(tenant.id),
        ).status_code
        == 200
    )
    assert (
        client.patch(
            f"/api/v1/branches/{branch_2.id}/",
            {"max_capacity": 130},
            format="json",
            HTTP_X_TENANT_ID=str(tenant.id),
        ).status_code
        == 403
    )

    # Owner can create a new branch
    client.force_authenticate(user=owner)
    create_res = client.post(
        "/api/v1/branches/",
        {"name": "Şube 3", "max_capacity": 150},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert create_res.status_code == 201
    assert create_res.json()["name"] == "Şube 3"
