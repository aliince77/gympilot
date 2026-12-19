from django.db import transaction
from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError
from .models import (
    ClassAttendanceStatus,
    GroupClassAttendance,
    GroupClassSession,
    PTPackage,
    PTSession,
    PTSessionStatus,
)


class TrainerConflictError(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_code = "PT_TRAINER_CONFLICT"
    default_detail = "Antrenörün bu saat aralığında başka bir seansı var."


@transaction.atomic
def schedule_pt_session(
    *, tenant, pt_package_id, branch, session_date, start_time, end_time
) -> PTSession:
    """Atomically books a PT session, preventing double-booking and balance overrun."""
    if end_time <= start_time:
        raise ValidationError({"end_time": "Bitiş saati başlangıç saatinden sonra olmalıdır."})

    pkg = PTPackage.objects.select_for_update().select_related("trainer", "member").get(
        id=pt_package_id, tenant=tenant
    )
    if pkg.remaining_sessions <= 0:
        raise ValidationError({"pt_package": "PT paketinizde kalan seans hakkı yok."})
    if session_date > pkg.expires_at:
        raise ValidationError({"session_date": "Seçilen tarih PT paketi geçerlilik süresini aşıyor."})

    conflict = PTSession.objects.filter(
        tenant=tenant,
        trainer=pkg.trainer,
        session_date=session_date,
        status=PTSessionStatus.SCHEDULED,
        start_time__lt=end_time,
        end_time__gt=start_time,
    ).exists()
    if conflict:
        raise TrainerConflictError()

    pkg.remaining_sessions -= 1
    pkg.save(update_fields=["remaining_sessions", "updated_at"])

    return PTSession.objects.create(
        tenant=tenant,
        pt_package=pkg,
        trainer=pkg.trainer,
        member=pkg.member,
        branch=branch,
        session_date=session_date,
        start_time=start_time,
        end_time=end_time,
        status=PTSessionStatus.SCHEDULED,
    )


@transaction.atomic
def cancel_pt_session(*, tenant, pt_session: PTSession) -> PTSession:
    """Cancels a scheduled PT session and refunds 1 session back to the package."""
    locked_session = PTSession.objects.select_for_update().get(id=pt_session.id, tenant=tenant)
    if locked_session.status != PTSessionStatus.SCHEDULED:
        raise ValidationError({"status": "Yalnızca planlı PT seansları iptal edilebilir."})

    pkg = PTPackage.objects.select_for_update().get(id=locked_session.pt_package_id, tenant=tenant)
    locked_session.status = PTSessionStatus.CANCELLED
    locked_session.save(update_fields=["status", "updated_at"])

    pkg.remaining_sessions += 1
    pkg.save(update_fields=["remaining_sessions", "updated_at"])
    return locked_session


@transaction.atomic
def enroll_in_group_class(*, tenant, class_session_id, member) -> GroupClassAttendance:
    """Atomically enrolls a member in a group class if capacity allows."""
    session = GroupClassSession.objects.select_for_update().get(id=class_session_id, tenant=tenant)
    if session.enrolled_count >= session.max_capacity:
        raise TrainerConflictError("Grup dersi kontenjanı dolu.")

    if GroupClassAttendance.objects.filter(
        tenant=tenant,
        class_session=session,
        member=member,
        status__in=[ClassAttendanceStatus.ENROLLED, ClassAttendanceStatus.ATTENDED],
    ).exists():
        raise ValidationError({"class_session": "Bu derse zaten kayıtlısınız."})

    session.enrolled_count += 1
    session.save(update_fields=["enrolled_count", "updated_at"])

    return GroupClassAttendance.objects.create(
        tenant=tenant,
        class_session=session,
        member=member,
        status=ClassAttendanceStatus.ENROLLED,
    )
