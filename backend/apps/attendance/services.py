import uuid
from datetime import timedelta
from django.core.cache import cache
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError
from apps.booking.models import Booking, BookingStatus
from apps.booking.services import MembershipWindowError, find_valid_membership_for_date
from apps.members.models import Member
from .models import CheckInEvent, CheckInStatus

QR_TOKEN_TTL_SECONDS = 45


class QrReplayError(APIException):
    status_code = status.HTTP_403_FORBIDDEN
    default_code = "QR_TOKEN_ALREADY_USED"
    default_detail = "Geçersiz veya süresi dolmuş QR kodu."


def _qr_cache_key(nonce: str) -> str:
    return f"gympilot:qr_nonce:{nonce}"


def issue_qr_token(*, tenant, member: Member) -> dict:
    """Issues a short-lived single-use QR nonce stored in cache."""
    nonce = uuid.uuid4().hex
    payload = {"tenant_id": str(tenant.id), "member_id": str(member.id)}
    cache.set(_qr_cache_key(nonce), payload, timeout=QR_TOKEN_TTL_SECONDS)
    return {
        "qr_token": nonce,
        "expires_in_seconds": QR_TOKEN_TTL_SECONDS,
        "member_id": str(member.id),
    }


def consume_qr_token(*, tenant, nonce: str) -> Member:
    """Atomically validates and deletes a single-use QR nonce (ATT-01)."""
    key = _qr_cache_key(nonce)
    payload = cache.get(key)
    if not payload or payload.get("tenant_id") != str(tenant.id):
        raise QrReplayError()

    # Delete immediately so screenshot/replay attempts fail with 403
    deleted = cache.delete(key)
    if not deleted:
        raise QrReplayError()

    return Member.objects.get(id=payload["member_id"], tenant=tenant)


@transaction.atomic
def perform_check_in(*, tenant, branch, member: Member, booking: Booking | None = None) -> CheckInEvent:
    """Checks a member in, validates active membership, and reconciles optional booking."""
    now = timezone.now()
    membership = find_valid_membership_for_date(tenant, member, now.date())
    if not membership:
        raise MembershipWindowError("Üyeliğiniz şu anda aktif değil.")

    if CheckInEvent.objects.filter(
        tenant=tenant, branch=branch, member=member, status=CheckInStatus.CHECKED_IN
    ).exists():
        raise ValidationError({"member": "Üye zaten içeride görünüyor."})

    if booking is not None:
        if booking.status != BookingStatus.CONFIRMED:
            raise ValidationError({"booking": "Rezervasyon giriş için uygun durumda değil."})
        booking.status = BookingStatus.CHECKED_IN
        booking.save(update_fields=["status", "updated_at"])

    expected_checkout = now + timedelta(minutes=branch.auto_checkout_minutes)
    return CheckInEvent.objects.create(
        tenant=tenant,
        branch=branch,
        member=member,
        booking=booking,
        status=CheckInStatus.CHECKED_IN,
        checked_in_at=now,
        expected_checkout_at=expected_checkout,
    )


@transaction.atomic
def perform_check_out(*, tenant, event: CheckInEvent) -> CheckInEvent:
    """Marks an active CheckInEvent as checked_out."""
    locked = CheckInEvent.objects.select_for_update().get(id=event.id, tenant=tenant)
    if locked.status != CheckInStatus.CHECKED_IN:
        raise ValidationError({"status": "Bu giriş kaydı zaten kapatılmış."})

    now = timezone.now()
    locked.status = CheckInStatus.CHECKED_OUT
    locked.checked_out_at = now
    locked.save(update_fields=["status", "checked_out_at", "updated_at"])

    if locked.booking and locked.booking.status == BookingStatus.CHECKED_IN:
        locked.booking.status = BookingStatus.COMPLETED
        locked.booking.save(update_fields=["status", "updated_at"])

    return locked


def run_auto_checkout(*, tenant=None, now=None) -> int:
    """Closes stale CheckInEvents whose expected_checkout_at has passed (ATT-02)."""
    now = now or timezone.now()
    qs = CheckInEvent.objects.filter(
        status=CheckInStatus.CHECKED_IN,
        expected_checkout_at__lte=now,
    )
    if tenant is not None:
        qs = qs.filter(tenant=tenant)
    return qs.update(status=CheckInStatus.AUTO_CHECKED_OUT, checked_out_at=now)


def get_branch_occupancy(*, tenant, branch) -> dict:
    """Returns live inside count and estimation flag when auto-checkout events exist."""
    today = timezone.now().date()
    current_inside = CheckInEvent.objects.filter(
        tenant=tenant, branch=branch, status=CheckInStatus.CHECKED_IN
    ).count()
    auto_checkout_count = CheckInEvent.objects.filter(
        tenant=tenant,
        branch=branch,
        status=CheckInStatus.AUTO_CHECKED_OUT,
        checked_in_at__date=today,
    ).count()

    return {
        "branch_id": str(branch.id),
        "max_capacity": branch.max_capacity,
        "current_inside": current_inside,
        "auto_checkout_count": auto_checkout_count,
        "is_estimated": auto_checkout_count > 0,
    }
