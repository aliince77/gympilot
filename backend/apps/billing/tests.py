import uuid
from decimal import Decimal
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from apps.billing.models import LedgerEntry, PaymentTransaction
from apps.members.models import Member
from apps.memberships.models import Membership, MembershipPlan, MembershipStatus
from apps.rbac.models import RoleChoices, TenantMembership
from apps.tenants.models import Tenant

User = get_user_model()


@pytest.mark.django_db
def test_dup01_member_duplicate_phone_per_tenant():
    tenant_a = Tenant.objects.create(name="Salon A", slug="salon-a")
    tenant_b = Tenant.objects.create(name="Salon B", slug="salon-b")
    reception = User.objects.create_user(username="rec", password="pw")
    TenantMembership.objects.create(user=reception, tenant=tenant_a, role=RoleChoices.RECEPTION)
    TenantMembership.objects.create(user=reception, tenant=tenant_b, role=RoleChoices.RECEPTION)

    client = APIClient()
    client.force_authenticate(user=reception)

    payload = {"first_name": "Ali", "last_name": "Yılmaz", "phone": "+905551112233"}
    assert client.post("/api/v1/members/", payload, format="json", HTTP_X_TENANT_ID=str(tenant_a.id)).status_code == 201

    # Duplicate in same tenant -> 409
    dup_res = client.post("/api/v1/members/", payload, format="json", HTTP_X_TENANT_ID=str(tenant_a.id))
    assert dup_res.status_code == 409
    assert dup_res.json()["code"] == "DUPLICATE_MEMBER"

    # Same phone in different tenant -> 201
    assert client.post("/api/v1/members/", payload, format="json", HTTP_X_TENANT_ID=str(tenant_b.id)).status_code == 201


@pytest.mark.django_db
def test_sec03_member_object_level_ledger_access():
    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    user_a = User.objects.create_user(username="member_a", password="pw")
    user_b = User.objects.create_user(username="member_b", password="pw")
    TenantMembership.objects.create(user=user_a, tenant=tenant, role=RoleChoices.MEMBER)
    TenantMembership.objects.create(user=user_b, tenant=tenant, role=RoleChoices.MEMBER)

    member_a = Member.objects.create(tenant=tenant, user=user_a, first_name="A", last_name="U", phone="111")
    member_b = Member.objects.create(tenant=tenant, user=user_b, first_name="B", last_name="U", phone="222")

    client = APIClient()
    client.force_authenticate(user=user_a)

    assert client.get(f"/api/v1/billing/members/{member_a.id}/ledger/", HTTP_X_TENANT_ID=str(tenant.id)).status_code == 200
    assert client.get(f"/api/v1/billing/members/{member_b.id}/ledger/", HTTP_X_TENANT_ID=str(tenant.id)).status_code == 403


@pytest.mark.django_db
def test_fin01_and_fin02_idempotent_payment_and_partial_refund_balance():
    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    owner = User.objects.create_user(username="owner", password="pw")
    TenantMembership.objects.create(user=owner, tenant=tenant, role=RoleChoices.OWNER)

    member = Member.objects.create(tenant=tenant, first_name="Zeynep", last_name="Kaya", phone="5550001122")
    plan = MembershipPlan.objects.create(tenant=tenant, name="12 Aylık", duration_days=365, price=Decimal("12000.00"))

    client = APIClient()
    client.force_authenticate(user=owner)

    # 1. Create membership -> 12.000 TL debit
    ms_res = client.post(
        "/api/v1/memberships/",
        {"member": str(member.id), "plan": str(plan.id), "start_date": "2026-12-18"},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert ms_res.status_code == 201
    membership_id = ms_res.json()["id"]

    # 2. Payment 3.000 TL twice with same Idempotency-Key (FIN-01)
    idem_key = str(uuid.uuid4())
    pay_payload = {
        "member_id": str(member.id),
        "membership_id": membership_id,
        "amount": "3000.00",
        "method": "pos",
    }
    pay_res1 = client.post(
        "/api/v1/billing/payments/",
        pay_payload,
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
        HTTP_IDEMPOTENCY_KEY=idem_key,
    )
    assert pay_res1.status_code == 201

    pay_res2 = client.post(
        "/api/v1/billing/payments/",
        pay_payload,
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
        HTTP_IDEMPOTENCY_KEY=idem_key,
    )
    assert pay_res2.status_code == 200
    assert pay_res2.json()["id"] == pay_res1.json()["id"]
    assert PaymentTransaction.objects.filter(tenant=tenant).count() == 1

    # 3. Partial refund 1.000 TL (FIN-02)
    refund_key = str(uuid.uuid4())
    ref_res = client.post(
        f"/api/v1/billing/payments/{pay_res1.json()['id']}/refund/",
        {"amount": "1000.00", "reason": "Kısmi iade"},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
        HTTP_IDEMPOTENCY_KEY=refund_key,
    )
    assert ref_res.status_code == 200
    assert ref_res.json()["status"] == "partially_refunded"

    # 4. Check net_balance == 10000.00 (12000 - 3000 + 1000)
    ledger_res = client.get(
        f"/api/v1/billing/members/{member.id}/ledger/",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert ledger_res.status_code == 200
    assert Decimal(ledger_res.json()["net_balance"]) == Decimal("10000.00")
    assert LedgerEntry.objects.filter(tenant=tenant, member=member).count() == 3


@pytest.mark.django_db
def test_freeze_and_upgrade_membership():
    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    owner = User.objects.create_user(username="owner", password="pw")
    TenantMembership.objects.create(user=owner, tenant=tenant, role=RoleChoices.OWNER)

    member = Member.objects.create(tenant=tenant, first_name="Can", last_name="Demir", phone="5559998877")
    basic = MembershipPlan.objects.create(tenant=tenant, name="Basic", duration_days=30, price=Decimal("1000.00"))
    pro = MembershipPlan.objects.create(tenant=tenant, name="Pro", duration_days=30, price=Decimal("1500.00"))

    client = APIClient()
    client.force_authenticate(user=owner)

    ms_res = client.post(
        "/api/v1/memberships/",
        {"member": str(member.id), "plan": str(basic.id), "start_date": "2026-12-01"},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    ms_id = ms_res.json()["id"]

    # Upgrade Basic -> Pro charges 500 TL diff
    upg_res = client.post(
        f"/api/v1/memberships/{ms_id}/upgrade/",
        {"new_plan_id": str(pro.id), "start_date": "2026-12-10"},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert upg_res.status_code == 201
    assert Membership.objects.get(id=ms_id).status == MembershipStatus.TRANSFERRED

    new_ms_id = upg_res.json()["id"]
    freeze_res = client.post(
        f"/api/v1/memberships/{new_ms_id}/freeze/",
        {"start_date": "2026-12-15", "end_date": "2026-12-19", "reason": "Tatil"},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert freeze_res.status_code == 200
    assert freeze_res.json()["status"] == "frozen"
    assert freeze_res.json()["days_extended"] == 5


@pytest.mark.django_db
def test_pos01_mini_pos_stock_deduction_and_e_wallet():
    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    owner = User.objects.create_user(username="owner", password="pw")
    TenantMembership.objects.create(user=owner, tenant=tenant, role=RoleChoices.OWNER)
    member = Member.objects.create(tenant=tenant, first_name="Ali", last_name="V", phone="5551")

    client = APIClient()
    client.force_authenticate(user=owner)

    # 1. Create product (Protein Shake, 80 TL, stock=2)
    p_res = client.post(
        "/api/v1/billing/products/",
        {"name": "Protein Shake", "category": "drink", "price": "80.00", "stock_quantity": 2},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert p_res.status_code == 201
    prod_id = p_res.json()["id"]

    # 2. Try buying via empty wallet -> 422 INSUFFICIENT_WALLET_BALANCE
    fail_wallet = client.post(
        "/api/v1/billing/pos/sell/",
        {"member_id": str(member.id), "product_id": prod_id, "quantity": 1, "payment_source": "wallet"},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
        HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
    )
    assert fail_wallet.status_code == 422
    assert fail_wallet.json()["code"] == "INSUFFICIENT_WALLET_BALANCE"

    # 3. Top up wallet 100 TL
    topup_res = client.post(
        "/api/v1/billing/wallet/topup/",
        {"member_id": str(member.id), "amount": "100.00"},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
        HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
    )
    assert topup_res.status_code == 201
    assert Decimal(topup_res.json()["wallet_balance"]) == Decimal("100.00")

    # 4. Buy 1 unit via wallet -> stock=1, wallet=20.00
    sale_res = client.post(
        "/api/v1/billing/pos/sell/",
        {"member_id": str(member.id), "product_id": prod_id, "quantity": 1, "payment_source": "wallet"},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
        HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
    )
    assert sale_res.status_code == 200
    assert sale_res.json()["remaining_stock"] == 1
    assert Decimal(sale_res.json()["wallet_balance"]) == Decimal("20.00")

    # 5. Try buying 5 units -> 409 OUT_OF_STOCK
    oos_res = client.post(
        "/api/v1/billing/pos/sell/",
        {"member_id": str(member.id), "product_id": prod_id, "quantity": 5, "payment_source": "cash"},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
        HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
    )
    assert oos_res.status_code == 409
    assert oos_res.json()["code"] == "OUT_OF_STOCK"


@pytest.mark.django_db
def test_rpt01_billing_balance_report():
    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    owner = User.objects.create_user(username="owner", password="pw")
    TenantMembership.objects.create(user=owner, tenant=tenant, role=RoleChoices.OWNER)

    m1 = Member.objects.create(tenant=tenant, first_name="Ali", last_name="A", phone="5551")
    plan = MembershipPlan.objects.create(
        tenant=tenant, name="Aylık", duration_days=30, price=Decimal("1500.00")
    )

    client = APIClient()
    client.force_authenticate(user=owner)
    client.post(
        "/api/v1/memberships/",
        {"member": str(m1.id), "plan": str(plan.id), "start_date": "2026-12-19"},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    client.post(
        "/api/v1/billing/payments/",
        {"member_id": str(m1.id), "amount": "500.00", "method": "pos"},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
        HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
    )

    rep = client.get("/api/v1/billing/reports/balances/", HTTP_X_TENANT_ID=str(tenant.id))
    assert rep.status_code == 200
    assert Decimal(rep.json()["grand_total_debit"]) == Decimal("1500.00")
    assert Decimal(rep.json()["grand_total_credit"]) == Decimal("500.00")
    assert Decimal(rep.json()["grand_net_balance"]) == Decimal("1000.00")
    assert rep.json()["members"][0]["last_transaction_at"] is not None


@pytest.mark.django_db
def test_exp01_excel_exports_for_all_billing_report_types():
    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    owner = User.objects.create_user(username="owner", password="pw")
    TenantMembership.objects.create(user=owner, tenant=tenant, role=RoleChoices.OWNER)

    m_debt = Member.objects.create(tenant=tenant, first_name="Borçlu", last_name="Üye", phone="5551")
    m_paid = Member.objects.create(tenant=tenant, first_name="Ödeyen", last_name="Üye", phone="5552")
    plan = MembershipPlan.objects.create(
        tenant=tenant, name="Aylık", duration_days=30, price=Decimal("1000.00")
    )

    client = APIClient()
    client.force_authenticate(user=owner)
    for m in (m_debt, m_paid):
        client.post(
            "/api/v1/memberships/",
            {"member": str(m.id), "plan": str(plan.id), "start_date": "2026-12-01"},
            format="json",
            HTTP_X_TENANT_ID=str(tenant.id),
        )
    client.post(
        "/api/v1/billing/payments/",
        {"member_id": str(m_paid.id), "amount": "1000.00", "method": "cash"},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
        HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
    )

    for rtype in ("balances", "debtors", "overdue", "ledger_details"):
        res = client.get(
            f"/api/v1/billing/reports/export/?report_type={rtype}",
            HTTP_X_TENANT_ID=str(tenant.id),
        )
        assert res.status_code == 200
        assert res.content[:2] == b"PK"  # Valid .xlsx zip header

    debtors_json = client.get(
        "/api/v1/billing/reports/export/?report_type=debtors&output=json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert len(debtors_json.json()["rows"]) == 1
    assert debtors_json.json()["rows"][0][0] == "Borçlu Üye"


@pytest.mark.django_db
def test_pay_mem01_member_self_service_online_payment_and_isolation():
    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    u1 = User.objects.create_user(username="u1", password="pw")
    u2 = User.objects.create_user(username="u2", password="pw")
    TenantMembership.objects.create(user=u1, tenant=tenant, role=RoleChoices.MEMBER)
    TenantMembership.objects.create(user=u2, tenant=tenant, role=RoleChoices.MEMBER)

    m1 = Member.objects.create(tenant=tenant, user=u1, first_name="Ali", last_name="A", phone="5551")
    m2 = Member.objects.create(tenant=tenant, user=u2, first_name="Veli", last_name="B", phone="5552")

    from apps.billing.models import LedgerDirection, LedgerEntry, LedgerEntryType

    LedgerEntry.objects.create(
        tenant=tenant,
        member=m1,
        entry_type=LedgerEntryType.MEMBERSHIP_CHARGE,
        direction=LedgerDirection.DEBIT,
        amount=Decimal("1000.00"),
        description="Aylık Paket",
    )

    client = APIClient()
    client.force_authenticate(user=u1)

    my_res = client.get("/api/v1/billing/my-ledger/", HTTP_X_TENANT_ID=str(tenant.id))
    assert my_res.status_code == 200
    assert Decimal(my_res.json()["net_balance"]) == Decimal("1000.00")

    # u1 pays 400 TL online
    pay_res = client.post(
        "/api/v1/billing/payments/",
        {"member_id": str(m1.id), "amount": "400.00", "method": "online"},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
        HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
    )
    assert pay_res.status_code == 201
    assert pay_res.json()["method"] == "online"

    # u1 cannot pay for u2 -> 403
    other_res = client.post(
        "/api/v1/billing/payments/",
        {"member_id": str(m2.id), "amount": "100.00", "method": "online"},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
        HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
    )
    assert other_res.status_code == 403
