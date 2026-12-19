import hashlib
import hmac
from decimal import Decimal
from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.audit.services import log_audit_event
from apps.members.models import Member
from apps.memberships.models import Membership
from apps.notifications.models import NotificationCategory, NotificationChannel
from apps.notifications.services import send_notification
from apps.rbac.models import RoleChoices
from apps.rbac.permissions import HasTenantRole, get_active_tenant_memberships
from apps.tenants.models import Tenant
from .models import LedgerEntry, PaymentMethod, PaymentTransaction
from .serializers import (
    CreatePaymentSerializer,
    LedgerEntrySerializer,
    PaymentTransactionSerializer,
    RefundPaymentSerializer,
)
from .services import calculate_member_balance, process_payment, refund_payment


class MemberLedgerView(APIView):
    """Returns member's ledger entries and net debt balance."""

    permission_classes = [HasTenantRole]
    allowed_roles = [
        RoleChoices.OWNER,
        RoleChoices.ACCOUNTANT,
        RoleChoices.RECEPTION,
        RoleChoices.MEMBER,
    ]

    def get(self, request, member_id):
        memberships = get_active_tenant_memberships(request)
        member = get_object_or_404(Member, id=member_id, tenant=request.tenant)

        staff_roles = {RoleChoices.OWNER, RoleChoices.ACCOUNTANT, RoleChoices.RECEPTION}
        if not any(m.role in staff_roles for m in memberships):
            if member.user_id != request.user.id:
                raise PermissionDenied("Başka bir üyenin cari hesabını görüntüleyemezsiniz.")

        entries = LedgerEntry.objects.filter(tenant=request.tenant, member=member)
        balance = calculate_member_balance(request.tenant, member)
        return Response(
            {
                "member_id": str(member.id),
                "net_balance": str(balance),
                "entries": LedgerEntrySerializer(entries, many=True).data,
            }
        )


class PaymentCreateView(APIView):
    """Records a payment idempotently using Idempotency-Key header."""

    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.OWNER, RoleChoices.ACCOUNTANT, RoleChoices.RECEPTION]

    def post(self, request):
        idempotency_key = request.headers.get("Idempotency-Key")
        if not idempotency_key:
            raise ValidationError({"Idempotency-Key": "Idempotency-Key başlığı zorunludur."})

        serializer = CreatePaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        member = get_object_or_404(Member, id=data["member_id"], tenant=request.tenant)
        membership = None
        if data.get("membership_id"):
            membership = get_object_or_404(
                Membership, id=data["membership_id"], tenant=request.tenant, member=member
            )

        payment, created = process_payment(
            tenant=request.tenant,
            member=member,
            membership=membership,
            amount=data["amount"],
            method=data["method"],
            idempotency_key=idempotency_key,
            note=data["note"],
        )
        log_audit_event(
            tenant=request.tenant,
            actor=request.user,
            action="payment.created" if created else "payment.idempotent_replay",
            target_type="PaymentTransaction",
            target_id=payment.id,
            metadata={"amount": str(payment.amount), "method": payment.method},
        )
        return Response(
            PaymentTransactionSerializer(payment).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class PaymentRefundView(APIView):
    """Processes full or partial refund idempotently."""

    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.OWNER, RoleChoices.ACCOUNTANT]

    def post(self, request, payment_id):
        idempotency_key = request.headers.get("Idempotency-Key")
        if not idempotency_key:
            raise ValidationError({"Idempotency-Key": "Idempotency-Key başlığı zorunludur."})

        serializer = RefundPaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        payment = get_object_or_404(PaymentTransaction, id=payment_id, tenant=request.tenant)
        updated_payment, _ = refund_payment(
            tenant=request.tenant,
            payment=payment,
            refund_amount=serializer.validated_data["amount"],
            idempotency_key=idempotency_key,
            reason=serializer.validated_data["reason"],
        )
        log_audit_event(
            tenant=request.tenant,
            actor=request.user,
            action="payment.refunded",
            target_type="PaymentTransaction",
            target_id=updated_payment.id,
            metadata={"refunded_amount": str(updated_payment.refunded_amount)},
        )
        return Response(PaymentTransactionSerializer(updated_payment).data, status=status.HTTP_200_OK)


class PaymentGatewayWebhookView(APIView):
    """Idempotent PSP webhook endpoint verified with HMAC-SHA256 signature."""

    permission_classes = [AllowAny]

    def post(self, request):
        signature = request.headers.get("X-Webhook-Signature", "")
        expected = hmac.new(
            settings.PAYMENT_WEBHOOK_SECRET.encode("utf-8"),
            request.body,
            hashlib.sha256,
        ).hexdigest()

        if not signature or not hmac.compare_digest(signature, expected):
            return Response(
                {
                    "code": "INVALID_WEBHOOK_SIGNATURE",
                    "message": "Geçersiz webhook imzası.",
                    "details": None,
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        data = request.data
        event_id = str(data.get("event_id", ""))
        tenant_id = data.get("tenant_id")
        member_id = data.get("member_id")
        amount = data.get("amount")
        if not event_id or not tenant_id or not member_id or not amount:
            raise ValidationError({"webhook": "event_id, tenant_id, member_id ve amount zorunludur."})

        tenant = get_object_or_404(Tenant, id=tenant_id, is_active=True)
        member = get_object_or_404(Member, id=member_id, tenant=tenant)

        payment, created = process_payment(
            tenant=tenant,
            member=member,
            amount=Decimal(str(amount)),
            method=PaymentMethod.ONLINE,
            idempotency_key=f"whk:{event_id}",
            note="Online sanal POS webhook",
        )
        send_notification(
            tenant=tenant,
            member=member,
            category=NotificationCategory.TRANSACTIONAL,
            channel=NotificationChannel.IN_APP,
            title="Ödeme Onaylandı",
            body=f"{payment.amount} TL tutarındaki online ödemeniz alındı.",
            dedup_key=f"pay_ok:{event_id}",
        )
        log_audit_event(
            tenant=tenant,
            actor=None,
            action="payment.webhook_processed" if created else "payment.webhook_replay",
            target_type="PaymentTransaction",
            target_id=payment.id,
        )
        return Response(
            {"received": True, "created": created, "payment_id": str(payment.id)},
            status=status.HTTP_200_OK,
        )
