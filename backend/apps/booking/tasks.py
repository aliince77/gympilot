from celery import shared_task
from django.db import transaction
from django.utils import timezone
from .models import TimeSlot, WaitlistEntry, WaitlistStatus
from .services import promote_waitlist_for_slot


@shared_task
def expire_stale_waitlist_invites_task() -> int:
    """Expires timed-out waitlist invitations and promotes the next eligible member."""
    now = timezone.now()
    stale = list(
        WaitlistEntry.objects.select_related("tenant", "time_slot")
        .filter(status=WaitlistStatus.INVITED, expires_at__lte=now)
    )
    expired_count = 0
    for entry in stale:
        with transaction.atomic():
            locked = WaitlistEntry.objects.select_for_update().get(id=entry.id)
            if locked.status != WaitlistStatus.INVITED:
                continue
            locked.status = WaitlistStatus.EXPIRED
            locked.save(update_fields=["status", "updated_at"])
            expired_count += 1

            slot = TimeSlot.objects.select_for_update().get(id=locked.time_slot_id)
            promote_waitlist_for_slot(tenant=locked.tenant, slot=slot)
    return expired_count
