from datetime import timedelta
from celery import shared_task
from django.db.models import Max
from django.utils import timezone
from apps.memberships.models import Membership, MembershipStatus
from apps.notifications.models import NotificationCategory, NotificationChannel
from apps.notifications.services import send_notification
from .models import ProgressMeasurement, WorkoutProgram


@shared_task
def send_workout_and_measurement_reminders_task() -> dict:
    """Sends deduplicated reminders for expiring workout programs and overdue measurements."""
    today = timezone.now().date()
    in_3_days = today + timedelta(days=3)
    cutoff_30 = today - timedelta(days=30)

    program_reminders = 0
    expiring_programs = WorkoutProgram.objects.select_related("tenant", "member").filter(
        is_active=True,
        end_date__gte=today,
        end_date__lte=in_3_days,
    )
    for prog in expiring_programs:
        _, created = send_notification(
            tenant=prog.tenant,
            member=prog.member,
            category=NotificationCategory.TRANSACTIONAL,
            channel=NotificationChannel.IN_APP,
            title="Antrenman Programınız Bitiyor",
            body=f"'{prog.title}' programınızın bitiş tarihi ({prog.end_date.isoformat()}) yaklaşıyor.",
            dedup_key=f"prog_exp:{prog.id}:{today.isoformat()}",
        )
        if created:
            program_reminders += 1

    measurement_reminders = 0
    active_memberships = Membership.objects.select_related("tenant", "member").filter(
        status=MembershipStatus.ACTIVE,
        start_date__lte=cutoff_30,
        end_date__gte=today,
    )
    seen_members = set()
    for ms in active_memberships:
        if ms.member_id in seen_members:
            continue
        seen_members.add(ms.member_id)

        last_measured = (
            ProgressMeasurement.objects.filter(tenant=ms.tenant, member=ms.member)
            .aggregate(last=Max("measured_date"))["last"]
        )
        if last_measured is not None and last_measured >= cutoff_30:
            continue

        _, created = send_notification(
            tenant=ms.tenant,
            member=ms.member,
            category=NotificationCategory.TRANSACTIONAL,
            channel=NotificationChannel.IN_APP,
            title="Gelişim Ölçümü Zamanı",
            body="Son 30 gündür yeni gelişim ölçümü eklemediniz. İlerlemenizi güncellemek ister misiniz?",
            dedup_key=f"meas_due:{ms.member_id}:{today.strftime('%Y-%m')}",
        )
        if created:
            measurement_reminders += 1

    return {
        "program_reminders": program_reminders,
        "measurement_reminders": measurement_reminders,
    }
