from datetime import date, time, timedelta
from decimal import Decimal
import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient
from apps.attendance.models import CheckInEvent, CheckInStatus
from apps.attendance.services import run_auto_checkout
from apps.booking.models import Booking, BookingStatus, TimeSlot, WaitlistEntry, WaitlistStatus
from apps.booking.services import BookingConflictError, create_booking
from apps.members.models import Member
from apps.memberships.models import Membership, MembershipPlan, MembershipStatus
from apps.rbac.models import RoleChoices, TenantMembership
from apps.tenants.models import Branch, Tenant

User = get_user_model()


def _setup_member(tenant, username, phone, plan, start_date, duration_days=None):
    user = User.objects.create_user(username=username, password="pw")
    TenantMembership.objects.create(user=user, tenant=tenant, role=RoleChoices.MEMBER)
    member = Member.objects.create(tenant=tenant, user=user, first_name=username, last_name="Test", phone=phone)
    days = duration_days if duration_days is not None else plan.duration_days
    ms = Membership.objects.create(
        tenant=tenant,
        member=member,
        plan=plan,
        status=MembershipStatus.ACTIVE,
        start_date=start_date,
        end_date=start_date + timedelta(days=days),
    )
    return user, member, ms


@pytest.mark.django_db
def test_con01_last_spot_conflict_prevents_overbooking():
    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    branch = Branch.objects.create(tenant=tenant, name="Merkez", max_capacity=100)
    plan = MembershipPlan.objects.create(tenant=tenant, name="Aylık", duration_days=30, price=Decimal("1000.00"))
    today = date.today()
    slot = TimeSlot.objects.create(
        tenant=tenant,
        branch=branch,
        slot_date=today,
        start_time=time(18, 0),
        end_time=time(19, 0),
        max_capacity=1,
    )

    _, member_1, _ = _setup_member(tenant, "m1", "5551", plan, today)
    _, member_2, _ = _setup_member(tenant, "m2", "5552", plan, today)

    b1 = create_booking(tenant=tenant, member=member_1, time_slot_id=slot.id)
    assert b1.status == BookingStatus.CONFIRMED

    with pytest.raises(BookingConflictError):
        create_booking(tenant=tenant, member=member_2, time_slot_id=slot.id)

    slot.refresh_from_db()
    assert slot.reserved_count == 1
    assert slot.available_spots == 0


@pytest.mark.django_db
def test_biz01_booking_beyond_membership_end_date_rejected():
    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    branch = Branch.objects.create(tenant=tenant, name="Merkez")
    plan = MembershipPlan.objects.create(tenant=tenant, name="Haftalık", duration_days=7, price=Decimal("500.00"))
    today = date.today()
    user, _, _ = _setup_member(tenant, "m1", "5551", plan, today, duration_days=5)

    future_slot = TimeSlot.objects.create(
        tenant=tenant,
        branch=branch,
        slot_date=today + timedelta(days=10),
        start_time=time(18, 0),
        end_time=time(19, 0),
        max_capacity=20,
    )

    client = APIClient()
    client.force_authenticate(user=user)
    res = client.post(
        "/api/v1/booking/bookings/",
        {"time_slot_id": str(future_slot.id)},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert res.status_code == 422
    assert res.json()["code"] == "MEMBERSHIP_EXPIRED_FOR_DATE"


@pytest.mark.django_db
def test_biz02_freeze_cancels_overlapping_bookings_and_releases_spot():
    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    branch = Branch.objects.create(tenant=tenant, name="Merkez")
    plan = MembershipPlan.objects.create(tenant=tenant, name="Aylık", duration_days=30, price=Decimal("1000.00"))
    today = date.today()
    user, _, ms = _setup_member(tenant, "m1", "5551", plan, today)

    slot = TimeSlot.objects.create(
        tenant=tenant,
        branch=branch,
        slot_date=today + timedelta(days=2),
        start_time=time(19, 0),
        end_time=time(20, 0),
        max_capacity=10,
    )

    client = APIClient()
    client.force_authenticate(user=user)
    b_res = client.post(
        "/api/v1/booking/bookings/",
        {"time_slot_id": str(slot.id)},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert b_res.status_code == 201
    booking_id = b_res.json()["id"]

    freeze_res = client.post(
        f"/api/v1/memberships/{ms.id}/freeze/",
        {
            "start_date": (today + timedelta(days=1)).isoformat(),
            "end_date": (today + timedelta(days=5)).isoformat(),
        },
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert freeze_res.status_code == 200
    assert freeze_res.json()["cancelled_bookings_count"] == 1
    assert Booking.objects.get(id=booking_id).status == BookingStatus.CANCELLED
    slot.refresh_from_db()
    assert slot.reserved_count == 0


@pytest.mark.django_db
def test_biz03_waitlist_skips_expired_membership_and_invites_next():
    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    branch = Branch.objects.create(tenant=tenant, name="Merkez")
    plan = MembershipPlan.objects.create(tenant=tenant, name="Aylık", duration_days=30, price=Decimal("1000.00"))
    today = date.today()
    slot = TimeSlot.objects.create(
        tenant=tenant,
        branch=branch,
        slot_date=today,
        start_time=time(18, 0),
        end_time=time(19, 0),
        max_capacity=1,
    )

    u1, m1, _ = _setup_member(tenant, "m1", "5551", plan, today)
    _, m2, ms2 = _setup_member(tenant, "m2", "5552", plan, today)
    u3, m3, ms3 = _setup_member(tenant, "m3", "5553", plan, today)

    b1 = create_booking(tenant=tenant, member=m1, time_slot_id=slot.id)
    w2 = WaitlistEntry.objects.create(tenant=tenant, time_slot=slot, member=m2, membership=ms2)
    w3 = WaitlistEntry.objects.create(tenant=tenant, time_slot=slot, member=m3, membership=ms3)

    # m2's membership expires before spot opens
    ms2.status = MembershipStatus.EXPIRED
    ms2.save(update_fields=["status"])

    client = APIClient()
    client.force_authenticate(user=u1)
    assert client.post(f"/api/v1/booking/bookings/{b1.id}/cancel/", HTTP_X_TENANT_ID=str(tenant.id)).status_code == 200

    w2.refresh_from_db()
    w3.refresh_from_db()
    assert w2.status == WaitlistStatus.SKIPPED
    assert w3.status == WaitlistStatus.INVITED

    # m3 accepts invitation
    client.force_authenticate(user=u3)
    acc_res = client.post(f"/api/v1/booking/waitlist/{w3.id}/accept/", HTTP_X_TENANT_ID=str(tenant.id))
    assert acc_res.status_code == 201
    assert acc_res.json()["status"] == BookingStatus.CONFIRMED


@pytest.mark.django_db
def test_att01_and_att02_qr_replay_and_auto_checkout():
    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    branch = Branch.objects.create(tenant=tenant, name="Merkez", max_capacity=50, auto_checkout_minutes=90)
    plan = MembershipPlan.objects.create(tenant=tenant, name="Aylık", duration_days=30, price=Decimal("1000.00"))
    today = date.today()

    reception = User.objects.create_user(username="rec", password="pw")
    TenantMembership.objects.create(user=reception, tenant=tenant, role=RoleChoices.RECEPTION)
    member_user, _, _ = _setup_member(tenant, "m1", "5551", plan, today)

    client = APIClient()
    client.force_authenticate(user=member_user)
    qr_res = client.post("/api/v1/attendance/qr-token/", HTTP_X_TENANT_ID=str(tenant.id))
    assert qr_res.status_code == 201
    qr_token = qr_res.json()["qr_token"]

    # First check-in succeeds
    client.force_authenticate(user=reception)
    in_res1 = client.post(
        "/api/v1/attendance/check-in/",
        {"branch_id": str(branch.id), "qr_token": qr_token},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert in_res1.status_code == 201
    event_id = in_res1.json()["id"]

    # Replay same QR -> 403 QR_TOKEN_ALREADY_USED (ATT-01)
    in_res2 = client.post(
        "/api/v1/attendance/check-in/",
        {"branch_id": str(branch.id), "qr_token": qr_token},
        format="json",
        HTTP_X_TENANT_ID=str(tenant.id),
    )
    assert in_res2.status_code == 403
    assert in_res2.json()["code"] == "QR_TOKEN_ALREADY_USED"

    # Simulate TTL expiration -> auto-checkout (ATT-02)
    future_now = timezone.now() + timedelta(minutes=95)
    closed = run_auto_checkout(tenant=tenant, now=future_now)
    assert closed == 1
    assert CheckInEvent.objects.get(id=event_id).status == CheckInStatus.AUTO_CHECKED_OUT

    occ_res = client.get(f"/api/v1/attendance/branches/{branch.id}/occupancy/", HTTP_X_TENANT_ID=str(tenant.id))
    assert occ_res.status_code == 200
    assert occ_res.json()["current_inside"] == 0
    assert occ_res.json()["auto_checkout_count"] == 1
    assert occ_res.json()["is_estimated"] is True
