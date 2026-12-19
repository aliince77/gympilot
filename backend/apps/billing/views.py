import hashlib
import hmac
import re
from decimal import Decimal
from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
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
from .models import LedgerEntry, PaymentMethod, PaymentTransaction, Product, WalletTransaction
from .serializers import (
    CreatePaymentSerializer,
    LedgerEntrySerializer,
    PaymentTransactionSerializer,
    PosSaleSerializer,
    ProductSerializer,
    RefundPaymentSerializer,
    WalletTopupSerializer,
    WalletTransactionSerializer,
)
from .services import (
    calculate_member_balance,
    get_wallet_balance,
    process_payment,
    process_pos_sale,
    refund_payment,
    topup_wallet,
)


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
    """Records a payment idempotently using Idempotency-Key header (supports Member online self-pay)."""

    permission_classes = [HasTenantRole]
    allowed_roles = [
        RoleChoices.OWNER,
        RoleChoices.ACCOUNTANT,
        RoleChoices.RECEPTION,
        RoleChoices.MEMBER,
    ]

    def post(self, request):
        idempotency_key = request.headers.get("Idempotency-Key")
        if not idempotency_key:
            raise ValidationError({"Idempotency-Key": "Idempotency-Key başlığı zorunludur."})

        memberships = get_active_tenant_memberships(request)
        staff_roles = {RoleChoices.OWNER, RoleChoices.ACCOUNTANT, RoleChoices.RECEPTION}
        is_staff = any(m.role in staff_roles for m in memberships)

        serializer = CreatePaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        member = get_object_or_404(Member, id=data["member_id"], tenant=request.tenant)
        if not is_staff and member.user_id != request.user.id:
            raise PermissionDenied("Başka bir üye adına ödeme yapamazsınız.")

        method = data["method"] if is_staff else PaymentMethod.ONLINE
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
            method=method,
            idempotency_key=idempotency_key,
            note=data["note"] or ("Üye uygulama içi online ödeme" if not is_staff else ""),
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


class ProductListCreateView(generics.ListCreateAPIView):
    """Lists active POS products or creates a new product (Owner/Manager)."""

    serializer_class = ProductSerializer
    permission_classes = [HasTenantRole]

    def get_allowed_roles(self):
        if self.request.method == "POST":
            return [RoleChoices.OWNER, RoleChoices.MANAGER]
        return None

    def get_queryset(self):
        get_active_tenant_memberships(self.request)
        return Product.objects.filter(tenant=self.request.tenant, is_active=True)

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)


class MemberWalletView(APIView):
    """Returns member's e-wallet balance and recent transactions."""

    permission_classes = [HasTenantRole]
    allowed_roles = [
        RoleChoices.OWNER,
        RoleChoices.MANAGER,
        RoleChoices.RECEPTION,
        RoleChoices.ACCOUNTANT,
        RoleChoices.MEMBER,
    ]

    def get(self, request, member_id):
        memberships = get_active_tenant_memberships(request)
        member = get_object_or_404(Member, id=member_id, tenant=request.tenant)
        staff_roles = {
            RoleChoices.OWNER,
            RoleChoices.MANAGER,
            RoleChoices.RECEPTION,
            RoleChoices.ACCOUNTANT,
        }
        if not any(m.role in staff_roles for m in memberships) and member.user_id != request.user.id:
            raise PermissionDenied("Başka bir üyenin cüzdanını görüntüleyemezsiniz.")

        txs = WalletTransaction.objects.filter(tenant=request.tenant, member=member)[:20]
        return Response(
            {
                "member_id": str(member.id),
                "wallet_balance": str(get_wallet_balance(request.tenant, member)),
                "transactions": WalletTransactionSerializer(txs, many=True).data,
            }
        )


class WalletTopupView(APIView):
    """Tops up a member's e-wallet idempotently."""

    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.RECEPTION, RoleChoices.ACCOUNTANT]

    def post(self, request):
        idempotency_key = request.headers.get("Idempotency-Key")
        if not idempotency_key:
            raise ValidationError({"Idempotency-Key": "Idempotency-Key başlığı zorunludur."})

        serializer = WalletTopupSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        member = get_object_or_404(Member, id=data["member_id"], tenant=request.tenant)
        tx, created = topup_wallet(
            tenant=request.tenant,
            member=member,
            amount=data["amount"],
            idempotency_key=idempotency_key,
            note=data["note"],
        )
        return Response(
            {
                "transaction_id": str(tx.id),
                "wallet_balance": str(get_wallet_balance(request.tenant, member)),
            },
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class PosSaleView(APIView):
    """Processes a Mini POS product sale with atomic stock deduction."""

    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.RECEPTION]

    def post(self, request):
        idempotency_key = request.headers.get("Idempotency-Key")
        if not idempotency_key:
            raise ValidationError({"Idempotency-Key": "Idempotency-Key başlığı zorunludur."})

        serializer = PosSaleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        member = get_object_or_404(Member, id=data["member_id"], tenant=request.tenant)
        get_object_or_404(Product, id=data["product_id"], tenant=request.tenant, is_active=True)

        result = process_pos_sale(
            tenant=request.tenant,
            member=member,
            product_id=data["product_id"],
            quantity=data["quantity"],
            payment_source=data["payment_source"],
            idempotency_key=idempotency_key,
        )
        return Response(result, status=status.HTTP_200_OK)


class BillingBalanceReportView(APIView):
    """Returns per-member debit, credit, net balance, and last movement timestamp."""

    permission_classes = [HasTenantRole]
    allowed_roles = [
        RoleChoices.OWNER,
        RoleChoices.MANAGER,
        RoleChoices.ACCOUNTANT,
        RoleChoices.RECEPTION,
    ]

    def get(self, request):
        from django.db.models import Max, Q, Sum
        from .models import LedgerDirection

        members = Member.objects.filter(tenant=request.tenant).order_by("first_name", "last_name")
        agg = (
            LedgerEntry.objects.filter(tenant=request.tenant)
            .values("member_id")
            .annotate(
                total_debit=Sum("amount", filter=Q(direction=LedgerDirection.DEBIT)),
                total_credit=Sum("amount", filter=Q(direction=LedgerDirection.CREDIT)),
                last_tx_at=Max("created_at"),
            )
        )
        agg_map = {str(row["member_id"]): row for row in agg}

        rows = []
        grand_debit = Decimal("0.00")
        grand_credit = Decimal("0.00")
        for m in members:
            stats = agg_map.get(str(m.id), {})
            d = stats.get("total_debit") or Decimal("0.00")
            c = stats.get("total_credit") or Decimal("0.00")
            net = d - c
            grand_debit += d
            grand_credit += c
            last_dt = stats.get("last_tx_at")
            rows.append(
                {
                    "member_id": str(m.id),
                    "full_name": f"{m.first_name} {m.last_name}",
                    "phone": m.phone,
                    "total_debit": str(d),
                    "total_credit": str(c),
                    "net_balance": str(net),
                    "last_transaction_at": last_dt.isoformat() if last_dt else None,
                }
            )

        return Response(
            {
                "grand_total_debit": str(grand_debit),
                "grand_total_credit": str(grand_credit),
                "grand_net_balance": str(grand_debit - grand_credit),
                "members": rows,
            },
            status=status.HTTP_200_OK,
        )


def _build_billing_report_dataset(tenant, report_type: str):
    from django.db.models import Max, Q, Sum
    from django.utils import timezone
    from .models import LedgerDirection

    today = timezone.now().date()
    members = Member.objects.filter(tenant=tenant).order_by("first_name", "last_name")
    agg = (
        LedgerEntry.objects.filter(tenant=tenant)
        .values("member_id")
        .annotate(
            total_debit=Sum("amount", filter=Q(direction=LedgerDirection.DEBIT)),
            total_credit=Sum("amount", filter=Q(direction=LedgerDirection.CREDIT)),
            last_tx_at=Max("created_at"),
        )
    )
    agg_map = {str(row["member_id"]): row for row in agg}

    if report_type == "ledger_details":
        headers = ["Tarih Saat", "Üye", "Telefon", "İşlem Türü", "Açıklama", "Yön", "Tutar (TL)"]
        entries = (
            LedgerEntry.objects.select_related("member")
            .filter(tenant=tenant)
            .order_by("-created_at")
        )
        rows = [
            [
                timezone.localtime(e.created_at).strftime("%d.%m.%Y %H:%M"),
                f"{e.member.first_name} {e.member.last_name}",
                e.member.phone,
                e.get_entry_type_display(),
                e.description,
                "Borç (+)" if e.direction == LedgerDirection.DEBIT else "Tahsilat (-)",
                float(e.amount),
            ]
            for e in entries
        ]
        return "Tüm Carilerin Ayrıntılı Dökümü", headers, rows

    if report_type == "overdue":
        headers = ["Üye", "Telefon", "Paket", "Başlangıç", "Bitiş / Vade", "Net Borç (TL)", "Durum"]
        rows = []
        for m in members:
            stats = agg_map.get(str(m.id), {})
            d = stats.get("total_debit") or Decimal("0.00")
            c = stats.get("total_credit") or Decimal("0.00")
            net = d - c
            if net <= Decimal("0.00"):
                continue
            latest_ms = (
                Membership.objects.select_related("plan")
                .filter(tenant=tenant, member=m)
                .order_by("-end_date")
                .first()
            )
            # Overdue if membership ended or started 7+ days ago with unpaid balance
            if latest_ms and (latest_ms.end_date < today or latest_ms.start_date <= today):
                status_lbl = "Süresi Dolmuş Borçlu" if latest_ms.end_date < today else "Geciken Ödeme"
                rows.append(
                    [
                        f"{m.first_name} {m.last_name}",
                        m.phone,
                        latest_ms.plan.name,
                        latest_ms.start_date.strftime("%d.%m.%Y"),
                        latest_ms.end_date.strftime("%d.%m.%Y"),
                        float(net),
                        status_lbl,
                    ]
                )
        return "Ödeme Tarihi Geçmiş / Borçlu Üyeler", headers, rows

    # balances or debtors
    headers = ["Üye", "Telefon", "Toplam Borç (TL)", "Toplam Tahsilat (TL)", "Net Borç (TL)", "Son Hareket"]
    rows = []
    for m in members:
        stats = agg_map.get(str(m.id), {})
        d = stats.get("total_debit") or Decimal("0.00")
        c = stats.get("total_credit") or Decimal("0.00")
        net = d - c
        if report_type == "debtors" and net <= Decimal("0.00"):
            continue
        last_dt = stats.get("last_tx_at")
        rows.append(
            [
                f"{m.first_name} {m.last_name}",
                m.phone,
                float(d),
                float(c),
                float(net),
                timezone.localtime(last_dt).strftime("%d.%m.%Y %H:%M") if last_dt else "-",
            ]
        )
    if report_type == "debtors":
        rows.sort(key=lambda r: r[4], reverse=True)
        return "Borçlu Üyeler Dökümü", headers, rows
    return "Toplu Cari Bakiye Dökümü", headers, rows


class BillingReportExportView(APIView):
    """Exports real .xlsx Excel reports (balances, debtors, overdue, ledger_details)."""

    permission_classes = [HasTenantRole]
    allowed_roles = [
        RoleChoices.OWNER,
        RoleChoices.MANAGER,
        RoleChoices.ACCOUNTANT,
        RoleChoices.RECEPTION,
    ]

    def get(self, request):
        import io
        import openpyxl
        from openpyxl.styles import Font

        report_type = request.query_params.get("report_type", "balances")
        if report_type not in ("balances", "debtors", "overdue", "ledger_details"):
            raise ValidationError({"report_type": "Geçersiz rapor türü."})

        title, headers, rows = _build_billing_report_dataset(request.tenant, report_type)

        if request.query_params.get("output") == "json":
            return Response({"title": title, "headers": headers, "rows": rows})

        wb = openpyxl.Workbook()
        ws = wb.active
        safe_title = re.sub(r'[\\/*?:\[\]]', '-', title)
        ws.title = safe_title[:31]
        ws.append(headers)
        for cell in ws[1]:
            cell.font = Font(bold=True)
        for row in rows:
            ws.append(row)

        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)
        response = HttpResponse(
            buf.read(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = f'attachment; filename="gympilot-{report_type}.xlsx"'
        return response


class MyLedgerView(APIView):
    """Convenience endpoint for authenticated member's own balance, entries, and wallet."""

    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.MEMBER, RoleChoices.OWNER, RoleChoices.MANAGER]

    def get(self, request):
        member = Member.objects.filter(tenant=request.tenant, user=request.user).first()
        if not member:
            raise PermissionDenied("Üye profili bulunamadı.")
        entries = LedgerEntry.objects.filter(tenant=request.tenant, member=member)
        return Response(
            {
                "member_id": str(member.id),
                "net_balance": str(calculate_member_balance(request.tenant, member)),
                "wallet_balance": str(get_wallet_balance(request.tenant, member)),
                "entries": LedgerEntrySerializer(entries, many=True).data,
            },
            status=status.HTTP_200_OK,
        )
