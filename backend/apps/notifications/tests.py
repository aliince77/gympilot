import hashlib
import hmac
import json
import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from apps.billing.models import PaymentTransaction
from apps.members.models import Member
from apps.notifications.models import (
    NotificationCategory,
    NotificationChannel,
    NotificationLog,
    NotificationStatus,
)
from apps.notifications.services import send_notification
from apps.rbac.models import RoleChoices, TenantMembership
from apps.tenants.models import Tenant

User = get_user_model()


@pytest.mark.django_db
def test_ntf01_marketing_consent_and_deduplication():
    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    member_user = User.objects.create_user(username="m1", password="pw")
    TenantMembership.objects.create(user=member_user, tenant=tenant, role=RoleChoices.MEMBER)
    member = Member.objects.create(
        tenant=tenant, user=member_user, first_name="Ali", last_name="A", phone="5551"
    )

    # 1. Marketing email without consent -> SKIPPED_NO_CONSENT
    mkt_log, _ = send_notification(
        tenant=tenant,
        member=member,
        category=NotificationCategory.MARKETING,
        channel=NotificationChannel.EMAIL,
        title="Kampanya",
        body="%20 indirim",
        dedup_key="camp-1",
    )
    assert mkt_log.status == NotificationStatus.SKIPPED_NO_CONSENT

    # 2. Transactional notification -> SENT, and duplicate dedup_key returns existing
    trn1, created1 = send_notification(
        tenant=tenant,
        member=member,
        category=NotificationCategory.TRANSACTIONAL,
        channel=NotificationChannel.IN_APP,
        title="Rezervasyon Onayı",
        body="18:00 slotunuz onaylandı.",
        dedup_key="book-123",
    )
    trn2, created2 = send_notification(
        tenant=tenant,
        member=member,
        category=NotificationCategory.TRANSACTIONAL,
        channel=NotificationChannel.IN_APP,
        title="Rezervasyon Onayı",
        body="18:00 slotunuz onaylandı.",
        dedup_key="book-123",
    )
    assert created1 is True
    assert created2 is False
    assert trn1.id == trn2.id
    assert trn1.status == NotificationStatus.SENT


@pytest.mark.django_db
def test_whk01_payment_webhook_hmac_verification_and_idempotency():
    tenant = Tenant.objects.create(name="Salon A", slug="salon-a")
    member = Member.objects.create(tenant=tenant, first_name="Ece", last_name="B", phone="5552")

    payload = {
        "event_id": "evt_iyzico_999",
        "tenant_id": str(tenant.id),
        "member_id": str(member.id),
        "amount": "750.00",
    }
    raw_body = json.dumps(payload).encode("utf-8")
    valid_sig = hmac.new(
        settings.PAYMENT_WEBHOOK_SECRET.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()

    client = APIClient()

    # 1. Invalid signature -> 403
    bad_res = client.post(
        "/api/v1/billing/webhooks/payment-gateway/",
        data=raw_body,
        content_type="application/json",
        HTTP_X_WEBHOOK_SIGNATURE="invalid-signature",
    )
    assert bad_res.status_code == 403
    assert bad_res.json()["code"] == "INVALID_WEBHOOK_SIGNATURE"

    # 2. Valid signature delivered twice -> 1 payment + 1 notification
    ok1 = client.post(
        "/api/v1/billing/webhooks/payment-gateway/",
        data=raw_body,
        content_type="application/json",
        HTTP_X_WEBHOOK_SIGNATURE=valid_sig,
    )
    ok2 = client.post(
        "/api/v1/billing/webhooks/payment-gateway/",
        data=raw_body,
        content_type="application/json",
        HTTP_X_WEBHOOK_SIGNATURE=valid_sig,
    )
    assert ok1.status_code == 200 and ok1.json()["created"] is True
    assert ok2.status_code == 200 and ok2.json()["created"] is False
    assert PaymentTransaction.objects.filter(tenant=tenant).count() == 1
    assert NotificationLog.objects.filter(tenant=tenant).count() == 1
