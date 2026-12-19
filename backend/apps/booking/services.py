from datetime import timedelta
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import APIException
from apps.memberships.models import Membership, MembershipStatus
from .models import Booking, BookingStatus, TimeSlot, WaitlistEntry, WaitlistStatus


class BookingConflictError(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_code = "BOOKING_SLOT_FULL"
    default_detail = "Seçtiğiniz saat az önce doldu. Bekleme listesine katılabilirsiniz."


class MembershipWindowError(APIException):
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    default_code = "MEMBERSHIP_EXPIRED_FOR_DATE"
    default_detail = "Üyeliğiniz bu tarih için geçerli değil."


def find_valid_membership_for_date(tenant, member, target_date) -> Membership | None:
    """Returns an active membership valid on target_date, or None."""
    qs = Membership.objects.filter(
        tenant=tenant,
        member=member,
        status=MembershipStatus.ACTIVE,
        start_date__lte=target_date,
        end_date__gte=target_date,
    ).order_by("-end_date")
    for ms in qs:
        if ms.remaining_entries is None or ms.remaining_entries > 0:
            return ms
    return None


@transaction.atomic
def create_booking(*, tenant, member, time_slot_id) -> Booking:
    """Atomically locks TimeSlot, validates membership & capacity, and creates Booking."""
    slot = TimeSlot.objects.select_for_update().get(id=time_slot_id, tenant=tenant)

    membership = find_valid_membership_for_date(tenant, member, slot.slot_date)
    if not membership:
        raise MembershipWindowError(
            "Üyeliğiniz bu tarih için aktif değil veya sona ermiş. Yenileme yaparak rezervasyon alabilirsiniz."
        )

    if Booking.objects.filter(
        tenant=tenant,
        time_slot=slot,
        member=member,
        status__in=[BookingStatus.CONFIRMED, BookingStatus.INVITED, BookingStatus.CHECKED_IN],
    ).exists():
        raise BookingConflictError("Bu saat dilimi için zaten aktif bir rezervasyonunuz var.")

    if slot.available_spots <= 0:
        raise BookingConflictError()

    slot.reserved_count += 1
    slot.save(update_fields=["reserved_count", "updated_at"])

    return Booking.objects.create(
        tenant=tenant,
        time_slot=slot,
        member=member,
        membership=membership,
        status=BookingStatus.CONFIRMED,
    )


def promote_waitlist_for_slot(*, tenant, slot: TimeSlot) -> WaitlistEntry | None:
    """Invites the next eligible member from waitlist; skips invalid memberships (BIZ-03)."""
    if slot.available_spots <= 0:
        return None

    waiting_entries = WaitlistEntry.objects.select_related("member").filter(
        tenant=tenant,
        time_slot=slot,
        status=WaitlistStatus.WAITING,
    ).order_by("created_at")

    now = timezone.now()
    for entry in waiting_entries:
        valid_ms = find_valid_membership_for_date(tenant, entry.member, slot.slot_date)
        if not valid_ms:
            entry.status = WaitlistStatus.SKIPPED
            entry.save(update_fields=["status", "updated_at"])
            continue

        entry.status = WaitlistStatus.INVITED
        entry.membership = valid_ms
        entry.invited_at = now
        entry.expires_at = now + timedelta(minutes=15)
        entry.save(update_fields=["status", "membership", "invited_at", "expires_at", "updated_at"])
        return entry

    return None


@transaction.atomic
def cancel_booking(*, tenant, booking: Booking) -> Booking:
    """Cancels a confirmed booking, releases capacity, and triggers waitlist promotion."""
    locked_booking = Booking.objects.select_for_update().select_related("time_slot").get(
        id=booking.id, tenant=tenant
    )
    if locked_booking.status != BookingStatus.CONFIRMED:
        raise BookingConflictError("Yalnızca onaylı rezervasyonlar iptal edilebilir.")

    slot = TimeSlot.objects.select_for_update().get(id=locked_booking.time_slot_id, tenant=tenant)
    locked_booking.status = BookingStatus.CANCELLED
    locked_booking.save(update_fields=["status", "updated_at"])

    if slot.reserved_count > 0:
        slot.reserved_count -= 1
        slot.save(update_fields=["reserved_count", "updated_at"])

    promote_waitlist_for_slot(tenant=tenant, slot=slot)
    return locked_booking


@transaction.atomic
def accept_waitlist_invite(*, tenant, entry: WaitlistEntry) -> Booking:
    """Converts an invited waitlist entry into a confirmed Booking."""
    locked_entry = WaitlistEntry.objects.select_for_update().select_related("time_slot", "member").get(
        id=entry.id, tenant=tenant
    )
    if locked_entry.status != WaitlistStatus.INVITED:
        raise BookingConflictError("Bu bekleme listesi daveti artık aktif değil.")

    slot = TimeSlot.objects.select_for_update().get(id=locked_entry.time_slot_id, tenant=tenant)
    valid_ms = find_valid_membership_for_date(tenant, locked_entry.member, slot.slot_date)
    if not valid_ms:
        locked_entry.status = WaitlistStatus.SKIPPED
        locked_entry.save(update_fields=["status", "updated_at"])
        raise MembershipWindowError()

    if slot.available_spots <= 0:
        raise BookingConflictError()

    locked_entry.status = WaitlistStatus.ACCEPTED
    locked_entry.save(update_fields=["status", "updated_at"])

    slot.reserved_count += 1
    slot.save(update_fields=["reserved_count", "updated_at"])

    return Booking.objects.create(
        tenant=tenant,
        time_slot=slot,
        member=locked_entry.member,
        membership=valid_ms,
        status=BookingStatus.CONFIRMED,
    )


def cancel_overlapping_bookings_for_freeze(*, tenant, membership: Membership, start_date, end_date) -> list[str]:
    """Cancels confirmed bookings & waiting entries in [start_date, end_date] when membership freezes (BIZ-02)."""
    overlapping = list(
        Booking.objects.select_related("time_slot")
        .filter(
            tenant=tenant,
            membership=membership,
            status=BookingStatus.CONFIRMED,
            time_slot__slot_date__gte=start_date,
            time_slot__slot_date__lte=end_date,
        )
    )
    cancelled_ids = []
    for b in overlapping:
        cancel_booking(tenant=tenant, booking=b)
        cancelled_ids.append(str(b.id))

    WaitlistEntry.objects.filter(
        tenant=tenant,
        membership=membership,
        status__in=[WaitlistStatus.WAITING, WaitlistStatus.INVITED],
        time_slot__slot_date__gte=start_date,
        time_slot__slot_date__lte=end_date,
    ).update(status=WaitlistStatus.CANCELLED)

    return cancelled_ids
