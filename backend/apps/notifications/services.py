from .models import (
    NotificationCategory,
    NotificationChannel,
    NotificationLog,
    NotificationPreference,
    NotificationStatus,
)


def send_notification(
    *,
    tenant,
    member,
    category: str,
    channel: str,
    title: str,
    body: str,
    dedup_key: str = "",
) -> tuple[NotificationLog, bool]:
    """Queues/dispatches a notification with deduplication and marketing consent checks."""
    if dedup_key:
        existing = NotificationLog.objects.filter(tenant=tenant, dedup_key=dedup_key).first()
        if existing:
            return existing, False

    pref, _ = NotificationPreference.objects.get_or_create(tenant=tenant, member=member)

    status = NotificationStatus.SENT
    if category == NotificationCategory.MARKETING:
        if channel == NotificationChannel.EMAIL and not pref.allow_marketing_email:
            status = NotificationStatus.SKIPPED_NO_CONSENT
        elif channel == NotificationChannel.SMS and not pref.allow_marketing_sms:
            status = NotificationStatus.SKIPPED_NO_CONSENT
        elif channel == NotificationChannel.PUSH and not pref.allow_push:
            status = NotificationStatus.SKIPPED_NO_CONSENT

    log = NotificationLog.objects.create(
        tenant=tenant,
        member=member,
        category=category,
        channel=channel,
        title=title,
        body=body,
        status=status,
        dedup_key=dedup_key,
    )
    return log, True
