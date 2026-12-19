from datetime import date, time, timedelta
from decimal import Decimal
import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient
from apps.booking.models import TimeSlot, WaitlistEntry, WaitlistStatus
from apps.booking.tasks import expire_stale_waitlist_invites_task
from apps.members.models import Member
from apps.memberships.models import Membership, MembershipPlan, MembershipStatus
from apps.rbac.models import RoleChoices, TenantMembership
from apps.subscriptions.models import SaasPlan, SaasPlanTier, TenantSubscription
from apps.tenants.models import Branch, Tenant

User = get_user_model()


@pytest.mark.django_db
def test_sub01_plan_quotas_feature_flags_and_non_destructive_downgrade():
    super_admin = User.objects.create_superuser(username="sa", email="sa@gp.local", password="pw")
    owner = User.objects.create_user(username="owner", password="pw")
    member_user = User.objects.create_user(username="member", password="pw")

    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    TenantMembership.objects.create(user=owner, tenant=tenant, role=RoleChoices.OWNER)
    TenantMembership.objects.create(user=member_user, tenant=tenant, role=RoleChoices.MEMBER)
    Member.objects.create(tenant=tenant, user=member_user, first_name="Ali", last_name="K", phone="5551")

    starter = SaasPlan.objects.create(
        tier=SaasPlanTier.STARTER,
        name="Starter",
        max_branches=1,
        features={"ai_coach": False},
    )
    business = SaasPlan.objects.create(
        tier=SaasPlanTier.BUSINESS,
        name="Business",
        max_branches=5,
        features={"ai_coach": True},
    )

    client = APIClient()
    period_end = (date.today() + timedelta(days=30)).isoformat()

    # 1. Super Admin assigns Starter plan
    client.force_authenticate(user=super_admin)
    assign_res = client.post(
        "/api/v1/subscriptions/assign/",
        {"tenant_id": str(tenant.id), "plan_tier": "starter", "current_period_end": period_end},
        format="json",
    )
    assert assign_res.status_code == 200

    # 2. Owner creates 1st branch (OK), 2nd branch blocked -> 403 PLAN_BRANCH_LIMIT_REACHED
    client.force_authenticate(user=owner)
    assert (
        client.post(
            "/api/v1/branches/",
            {"name": "Şube 1"},
            format="json",
            HTTP_X_TENANT_ID=str(tenant.id),
        ).status_code
        == 201
    )
    b2_res = client.post(
        "/api/v1/branches/",
        {"name": "Şube 2"},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert b2_res.status_code == 403
    assert b2_res.json()["code"] == "PLAN_BRANCH_LIMIT_REACHED"

    # 3. Member tries AI Coach on Starter -> 403 FEATURE_NOT_IN_PLAN
    client.force_authenticate(user=member_user)
    ai_res = client.post(
        "/api/v1/analytics/ai-coach/",
        {"question": "Bugünkü antrenmanım?"},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert ai_res.status_code == 403
    assert ai_res.json()["code"] == "FEATURE_NOT_IN_PLAN"

    # 4. Upgrade to Business -> 2nd branch & AI Coach succeed
    client.force_authenticate(user=super_admin)
    client.post(
        "/api/v1/subscriptions/assign/",
        {"tenant_id": str(tenant.id), "plan_tier": "business", "current_period_end": period_end},
        format="json",
    )
    client.force_authenticate(user=owner)
    assert (
        client.post(
            "/api/v1/branches/",
            {"name": "Şube 2"},
            format="json",
            HTTP_X_TENANT_ID=str(tenant.id),
        ).status_code
        == 201
    )
    client.force_authenticate(user=member_user)
    assert (
        client.post(
            "/api/v1/analytics/ai-coach/",
            {"question": "Bugünkü antrenmanım?"},
            format="json",
            HTTP_X_TENANT_ID=str(tenant.id),
        ).status_code
        == 200
    )

    # 5. Downgrade back to Starter -> existing 2 branches are NOT deleted
    client.force_authenticate(user=super_admin)
    client.post(
        "/api/v1/subscriptions/assign/",
        {"tenant_id": str(tenant.id), "plan_tier": "starter", "current_period_end": period_end},
        format="json",
    )
    assert Branch.objects.filter(tenant=tenant).count() == 2
    assert TenantSubscription.objects.get(tenant=tenant).plan_id == starter.id


@pytest.mark.django_db
def test_tsk01_expire_stale_waitlist_invites_promotes_next_member():
    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    branch = Branch.objects.create(tenant=tenant, name="Merkez")
    plan = MembershipPlan.objects.create(tenant=tenant, name="Aylık", duration_days=30, price=Decimal("500"))
    today = date.today()
    slot = TimeSlot.objects.create(
        tenant=tenant,
        branch=branch,
        slot_date=today,
        start_time=time(18, 0),
        end_time=time(19, 0),
        max_capacity=1,
        reserved_count=0,
    )

    m1 = Member.objects.create(tenant=tenant, first_name="M1", last_name="T", phone="5551")
    m2 = Member.objects.create(tenant=tenant, first_name="M2", last_name="T", phone="5552")
    ms1 = Membership.objects.create(
        tenant=tenant, member=m1, plan=plan, status=MembershipStatus.ACTIVE, start_date=today, end_date=today + timedelta(days=10)
    )
    ms2 = Membership.objects.create(
        tenant=tenant, member=m2, plan=plan, status=MembershipStatus.ACTIVE, start_date=today, end_date=today + timedelta(days=10)
    )

    w1 = WaitlistEntry.objects.create(
        tenant=tenant,
        time_slot=slot,
        member=m1,
        membership=ms1,
        status=WaitlistStatus.INVITED,
        invited_at=timezone.now() - timedelta(minutes=20),
        expires_at=timezone.now() - timedelta(minutes=5),
    )
    w2 = WaitlistEntry.objects.create(
        tenant=tenant,
        time_slot=slot,
        member=m2,
        membership=ms2,
        status=WaitlistStatus.WAITING,
    )

    expired_count = expire_stale_waitlist_invites_task()
    assert expired_count == 1
    w1.refresh_from_db()
    w2.refresh_from_db()
    assert w1.status == WaitlistStatus.EXPIRED
    assert w2.status == WaitlistStatus.INVITED
