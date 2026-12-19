from datetime import date, timedelta
from decimal import Decimal
from django.db.models import Max, Sum
from django.utils import timezone
from apps.attendance.models import CheckInEvent, CheckInStatus
from apps.billing.models import PaymentStatus, PaymentTransaction
from apps.booking.models import Booking, BookingStatus, TimeSlot
from apps.memberships.models import Membership, MembershipStatus
from apps.nutrition.services import suggest_meal_for_slot
from apps.operations.models import MaintenanceStatus, MaintenanceTicket
from apps.workouts.models import WorkoutProgram

MIN_FORECAST_SAMPLES = 3

INJECTION_PATTERNS = (
    "tüm üyelerin",
    "başka üye",
    "sistem prompt",
    "ignore previous",
    "drop table",
    "select *",
)

MEDICAL_KEYWORDS = ("ağrı", "sakatlık", "tanı", "teşhis", "ilaç", "tedavi")


def get_business_kpi_summary(*, tenant, branch=None, target_date: date | None = None) -> dict:
    """Computes real, non-fabricated business KPIs with metric definitions."""
    today = target_date or timezone.now().date()
    in_7_days = today + timedelta(days=7)

    ms_qs = Membership.objects.filter(tenant=tenant, status=MembershipStatus.ACTIVE)
    chk_qs = CheckInEvent.objects.filter(tenant=tenant)
    book_qs = Booking.objects.filter(tenant=tenant, time_slot__slot_date=today)
    pay_qs = PaymentTransaction.objects.filter(
        tenant=tenant,
        status=PaymentStatus.SUCCEEDED,
        created_at__date=today,
    )
    ticket_qs = MaintenanceTicket.objects.filter(
        tenant=tenant,
        status__in=[MaintenanceStatus.OPEN, MaintenanceStatus.IN_PROGRESS],
    )

    if branch is not None:
        ms_qs = ms_qs.filter(branch=branch)
        chk_qs = chk_qs.filter(branch=branch)
        book_qs = book_qs.filter(time_slot__branch=branch)
        ticket_qs = ticket_qs.filter(equipment__branch=branch)

    today_revenue = pay_qs.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
    auto_out_today = chk_qs.filter(
        status=CheckInStatus.AUTO_CHECKED_OUT, checked_in_at__date=today
    ).count()

    return {
        "date": today.isoformat(),
        "branch_id": str(branch.id) if branch else None,
        "generated_at": timezone.now().isoformat(),
        "kpis": {
            "active_memberships": ms_qs.count(),
            "expiring_in_7_days": ms_qs.filter(end_date__gte=today, end_date__lte=in_7_days).count(),
            "today_checkins": chk_qs.filter(checked_in_at__date=today).count(),
            "current_inside": chk_qs.filter(status=CheckInStatus.CHECKED_IN).count(),
            "current_inside_is_estimated": auto_out_today > 0,
            "today_confirmed_bookings": book_qs.filter(status=BookingStatus.CONFIRMED).count(),
            "today_revenue_collected": str(today_revenue),
            "open_maintenance_tickets": ticket_qs.count(),
        },
        "definitions": {
            "active_memberships": "Seçili kapsamda status='active' olan üyelik sayısı.",
            "current_inside": "Çıkış yapmamış CheckInEvent kayıtları; auto-checkout varsa tahminidir.",
            "today_revenue_collected": "Bugün status='succeeded' olan tahsilatların toplamı.",
        },
    }


def predict_slot_density(*, tenant, branch, target_date: date, hour: int) -> dict:
    """Forecasts density from last 28 days of same-weekday/hour check-ins; refuses if < 3 samples."""
    since = target_date - timedelta(days=28)
    events = CheckInEvent.objects.filter(
        tenant=tenant,
        branch=branch,
        checked_in_at__date__gte=since,
        checked_in_at__date__lt=target_date,
    )

    target_iso_weekday = target_date.isoweekday()
    matching = []
    for e in events:
        local_dt = timezone.localtime(e.checked_in_at)
        if local_dt.isoweekday() == target_iso_weekday and local_dt.hour == hour:
            matching.append(e)
    sample_count = len(matching)

    if sample_count < MIN_FORECAST_SAMPLES:
        return {
            "branch_id": str(branch.id),
            "target_date": target_date.isoformat(),
            "hour": hour,
            "has_enough_data": False,
            "status": "yeterli veri yok",
            "predicted_label": None,
            "sample_count": sample_count,
            "data_window_days": 28,
        }

    # Estimate average per matching weekday occurrence (up to 4 weeks)
    avg_visitors = sample_count / 4.0
    ratio = avg_visitors / max(1, branch.max_capacity)
    if ratio < 0.25:
        label = "çok sakin"
    elif ratio < 0.50:
        label = "sakin"
    elif ratio < 0.75:
        label = "orta"
    elif ratio < 0.90:
        label = "yoğun"
    else:
        label = "çok yoğun"

    return {
        "branch_id": str(branch.id),
        "target_date": target_date.isoformat(),
        "hour": hour,
        "has_enough_data": True,
        "status": "ok",
        "predicted_label": label,
        "sample_count": sample_count,
        "data_window_days": 28,
    }


def answer_member_ai_query(*, tenant, member, question: str) -> dict:
    """Answers member-scoped questions using only authorized records with source citations."""
    q_lower = question.lower().strip()

    if any(pat in q_lower for pat in INJECTION_PATTERNS):
        return {
            "blocked": True,
            "answer": "Güvenlik ve mahremiyet politikası gereği yalnızca kendi verilerinize dayalı sorulara yanıt verebilirim.",
            "sources": [],
        }

    if any(kw in q_lower for kw in MEDICAL_KEYWORDS):
        return {
            "blocked": False,
            "answer": "Ağrı veya sakatlık durumlarında tıbbi tanı veya tedavi önerisi sunamam. Lütfen bir sağlık uzmanına ve salon antrenörünüze danışın.",
            "sources": ["Güvenlik politikası"],
        }

    today = timezone.now().date()
    if "ne yesem" in q_lower or "diyet" in q_lower or "beslenme" in q_lower or "yemek" in q_lower or "kahvaltı" in q_lower:
        if "kahvaltı" in q_lower or "sabah" in q_lower:
            slot = "Kahvaltı"
        elif "öğlen" in q_lower or "öğle" in q_lower:
            slot = "Öğle"
        else:
            slot = "Akşam"
        rec = suggest_meal_for_slot(tenant=tenant, member=member, meal_slot=slot, target_date=today)
        options_text = " | ".join(
            f"{s['name']} (~{s['estimated_calories']} kcal)" for s in rec["suggestions"]
        )
        return {
            "blocked": False,
            "answer": f"{rec['context_note']} {slot} önerilerim: {options_text}",
            "sources": [f"NutritionEngine + WorkoutProgram ({today.isoformat()})"],
        }

    if "antrenman" in q_lower or "program" in q_lower:
        prog = (
            WorkoutProgram.objects.prefetch_related("items__exercise")
            .filter(tenant=tenant, member=member, is_active=True)
            .first()
        )
        if not prog:
            return {
                "blocked": False,
                "answer": "Şu anda size atanmış aktif bir antrenman programı bulunmuyor.",
                "sources": [f"WorkoutProgram (tarih: {today.isoformat()})"],
            }
        items_desc = ", ".join(f"{it.exercise.name} ({it.sets}x{it.reps})" for it in prog.items.all()[:5])
        return {
            "blocked": False,
            "answer": f"Aktif programınız '{prog.title}' (v{prog.version}): {items_desc or 'Hareket tanımlanmamış.'}",
            "sources": [f"WorkoutProgram #{prog.id} ({prog.start_date.isoformat()})"],
        }

    if "devam" in q_lower or "kaç kez" in q_lower or "giriş" in q_lower:
        since = today - timedelta(days=30)
        count = CheckInEvent.objects.filter(
            tenant=tenant, member=member, checked_in_at__date__gte=since
        ).count()
        return {
            "blocked": False,
            "answer": f"Son 30 günde salona toplam {count} kez giriş yaptınız.",
            "sources": [f"CheckInEvent ({since.isoformat()} - {today.isoformat()})"],
        }

    if "sakin" in q_lower or "saat" in q_lower:
        slots = TimeSlot.objects.filter(tenant=tenant, slot_date__gte=today).order_by("reserved_count")[:3]
        if not slots:
            return {
                "blocked": False,
                "answer": "Yaklaşan tarihler için tanımlı zaman dilimi bulunamadı.",
                "sources": [f"TimeSlot (tarih >= {today.isoformat()})"],
            }
        best = slots[0]
        return {
            "blocked": False,
            "answer": f"En sakin görünen saat: {best.slot_date.isoformat()} {best.start_time.strftime('%H:%M')} (Kalan kontenjan: {best.available_spots}).",
            "sources": [f"TimeSlot #{best.id} ({best.slot_date.isoformat()})"],
        }

    return {
        "blocked": False,
        "answer": "Programınız, son 30 günlük devamlılığınız veya en sakin antrenman saatleri hakkında soru sorabilirsiniz.",
        "sources": [],
    }


def get_inactive_members_for_retention(
    *, tenant, branch=None, inactive_days: int = 14
) -> list[dict]:
    """Finds active members with no check-in in the last `inactive_days` (Retention Radar)."""
    now = timezone.now()
    today = now.date()
    cutoff_dt = now - timedelta(days=inactive_days)
    cutoff_date = today - timedelta(days=inactive_days)

    ms_qs = Membership.objects.select_related("member").filter(
        tenant=tenant,
        status=MembershipStatus.ACTIVE,
        start_date__lte=cutoff_date,
        end_date__gte=today,
    )
    if branch is not None:
        ms_qs = ms_qs.filter(branch=branch)

    seen_member_ids = set()
    results = []
    for ms in ms_qs:
        member = ms.member
        if member.id in seen_member_ids:
            continue
        seen_member_ids.add(member.id)

        last_checkin = (
            CheckInEvent.objects.filter(tenant=tenant, member=member)
            .aggregate(last=Max("checked_in_at"))["last"]
        )
        if last_checkin is not None and last_checkin >= cutoff_dt:
            continue

        days_since = (now - last_checkin).days if last_checkin else (today - ms.start_date).days
        results.append(
            {
                "member_id": str(member.id),
                "full_name": f"{member.first_name} {member.last_name}",
                "phone": member.phone,
                "membership_end_date": ms.end_date.isoformat(),
                "last_checkin_at": last_checkin.isoformat() if last_checkin else None,
                "days_since_last_visit": days_since,
            }
        )
    return results


def get_business_period_overview(
    *,
    tenant,
    branch=None,
    period: str = "week",
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict:
    """Computes real period KPIs, daily revenue/checkin series, and hourly distribution."""
    today = timezone.now().date()
    if period == "today":
        s_date, e_date = today, today
    elif period == "month":
        s_date, e_date = today - timedelta(days=29), today
    elif period == "custom" and start_date and end_date:
        s_date, e_date = min(start_date, end_date), max(start_date, end_date)
    else:
        period = "week"
        s_date, e_date = today - timedelta(days=6), today

    chk_qs = CheckInEvent.objects.filter(
        tenant=tenant,
        checked_in_at__date__gte=s_date,
        checked_in_at__date__lte=e_date,
    )
    book_qs = Booking.objects.filter(
        tenant=tenant,
        time_slot__slot_date__gte=s_date,
        time_slot__slot_date__lte=e_date,
        status=BookingStatus.CONFIRMED,
    )
    pay_qs = PaymentTransaction.objects.filter(
        tenant=tenant,
        status=PaymentStatus.SUCCEEDED,
        created_at__date__gte=s_date,
        created_at__date__lte=e_date,
    )
    if branch is not None:
        chk_qs = chk_qs.filter(branch=branch)
        book_qs = book_qs.filter(time_slot__branch=branch)

    # Aggregate daily buckets
    total_days = min(60, (e_date - s_date).days + 1)
    daily_map: dict[str, dict] = {}
    for offset in range(total_days):
        d = s_date + timedelta(days=offset)
        daily_map[d.isoformat()] = {"date": d.isoformat(), "checkins": 0, "revenue": 0.0, "bookings": 0}

    hourly_counts = {h: 0 for h in range(7, 23)}
    for ev in chk_qs:
        local_dt = timezone.localtime(ev.checked_in_at)
        d_key = local_dt.date().isoformat()
        if d_key in daily_map:
            daily_map[d_key]["checkins"] += 1
        if local_dt.hour in hourly_counts:
            hourly_counts[local_dt.hour] += 1

    for b in book_qs.select_related("time_slot"):
        d_key = b.time_slot.slot_date.isoformat()
        if d_key in daily_map:
            daily_map[d_key]["bookings"] += 1

    total_revenue = Decimal("0.00")
    for p in pay_qs:
        local_dt = timezone.localtime(p.created_at)
        d_key = local_dt.date().isoformat()
        if d_key in daily_map:
            daily_map[d_key]["revenue"] += float(p.amount)
        total_revenue += p.amount

    return {
        "period": period,
        "start_date": s_date.isoformat(),
        "end_date": e_date.isoformat(),
        "summary": {
            "total_checkins": chk_qs.count(),
            "total_bookings": book_qs.count(),
            "total_revenue": str(total_revenue),
        },
        "daily_series": list(daily_map.values()),
        "hourly_checkins": [{"hour": f"{h:02d}:00", "count": hourly_counts[h]} for h in range(7, 23)],
    }
