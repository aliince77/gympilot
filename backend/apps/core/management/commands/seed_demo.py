from datetime import date, datetime, time, timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from apps.attendance.models import CheckInEvent, CheckInStatus
from apps.billing.models import (
    LedgerDirection,
    LedgerEntry,
    LedgerEntryType,
    PaymentMethod,
    PaymentTransaction,
    Product,
    ProductCategory,
)
from apps.billing.services import process_payment, topup_wallet
from apps.booking.models import Booking, BookingStatus, TimeSlot
from apps.crm.models import Lead, LeadStage, SupportTicket
from apps.members.models import Member
from apps.memberships.models import Membership, MembershipPlan, MembershipStatus
from apps.operations.models import (
    EquipmentAsset,
    EquipmentStatus,
    Locker,
    LockerStatus,
    MaintenanceTicket,
)
from apps.rbac.models import RoleChoices, TenantMembership
from apps.tenants.models import Branch, Tenant
from apps.trainers.models import GroupClassSession, TrainerProfile
from apps.workouts.models import (
    Exercise,
    MuscleGroup,
    ProgressMeasurement,
    WorkoutProgram,
    WorkoutProgramItem,
)

User = get_user_model()


class Command(BaseCommand):
    help = "Idempotent rich 14-member demo data seeder across all GymPilot modules."

    @transaction.atomic
    def handle(self, *args, **options):
        now = timezone.now()
        today = now.date()

        tenant, _ = Tenant.objects.get_or_create(
            slug="demo-club",
            defaults={"name": "GymPilot Demo Club", "is_active": True},
        )
        branch_main, _ = Branch.objects.get_or_create(
            tenant=tenant,
            name="Merkez Şube",
            defaults={"max_capacity": 60, "auto_checkout_minutes": 120},
        )
        branch_studio, _ = Branch.objects.get_or_create(
            tenant=tenant,
            name="Kadıköy Stüdyo",
            defaults={"max_capacity": 35, "auto_checkout_minutes": 90},
        )

        # Staff & Demo Users
        owner_user, created = User.objects.get_or_create(
            username="owner_demo",
            defaults={"email": "owner@demo.local", "first_name": "Murat", "last_name": "Kaya"},
        )
        if created:
            owner_user.set_password("demo1234")
            owner_user.save()
        TenantMembership.objects.get_or_create(
            user=owner_user, tenant=tenant, role=RoleChoices.OWNER
        )

        coach_user, created = User.objects.get_or_create(
            username="coach_demo",
            defaults={"email": "coach@demo.local", "first_name": "Burak", "last_name": "Arslan"},
        )
        if created:
            coach_user.set_password("demo1234")
            coach_user.save()
        TenantMembership.objects.get_or_create(
            user=coach_user, tenant=tenant, role=RoleChoices.TRAINER
        )
        trainer_profile, _ = TrainerProfile.objects.get_or_create(
            tenant=tenant,
            user=coach_user,
            defaults={"specialties": "Hipertrofi, Fonksiyonel Antrenman, Pilates"},
        )

        member_user, created = User.objects.get_or_create(
            username="member_demo",
            defaults={"email": "member@demo.local", "first_name": "Ayşe", "last_name": "Demir"},
        )
        if created:
            member_user.set_password("demo1234")
            member_user.save()
        TenantMembership.objects.get_or_create(
            user=member_user, tenant=tenant, role=RoleChoices.MEMBER
        )

        # Plans
        plan_monthly, _ = MembershipPlan.objects.get_or_create(
            tenant=tenant, name="Aylık Standart", defaults={"duration_days": 30, "price": Decimal("1500.00")}
        )
        plan_quarterly, _ = MembershipPlan.objects.get_or_create(
            tenant=tenant, name="3 Aylık Avantaj", defaults={"duration_days": 90, "price": Decimal("3900.00")}
        )
        plan_yearly, _ = MembershipPlan.objects.get_or_create(
            tenant=tenant, name="Yıllık VIP", defaults={"duration_days": 365, "price": Decimal("12000.00")}
        )
        plan_student, _ = MembershipPlan.objects.get_or_create(
            tenant=tenant, name="Öğrenci Paketi", defaults={"duration_days": 30, "price": Decimal("1100.00")}
        )

        # 14 Realistic Members with varied scenarios
        member_specs = [
            # (first, last, phone, user_obj, plan, start_offset_days, status, paid_amount, scenario)
            ("Ayşe", "Demir", "+905550000001", member_user, plan_monthly, 0, MembershipStatus.ACTIVE, Decimal("1500.00"), "checked_in_now"),
            ("Emre", "Yılmaz", "+905550000002", None, plan_yearly, -40, MembershipStatus.ACTIVE, Decimal("6000.00"), "checked_in_now"),
            ("Zeynep", "Kaya", "+905550000003", None, plan_quarterly, -20, MembershipStatus.ACTIVE, Decimal("3900.00"), "checked_in_now"),
            ("Can", "Öztürk", "+905550000004", None, plan_student, -10, MembershipStatus.ACTIVE, Decimal("500.00"), "checked_in_now"),
            ("Selin", "Aydın", "+905550000005", None, plan_monthly, -26, MembershipStatus.ACTIVE, Decimal("1500.00"), "expiring_soon"),
            ("Mert", "Çelik", "+905550000006", None, plan_monthly, -25, MembershipStatus.ACTIVE, Decimal("1000.00"), "expiring_soon"),
            ("Elif", "Şahin", "+905550000007", None, plan_yearly, -30, MembershipStatus.ACTIVE, Decimal("12000.00"), "inactive_retention"),
            ("Kerem", "Koç", "+905550000008", None, plan_quarterly, -28, MembershipStatus.ACTIVE, Decimal("2000.00"), "inactive_retention"),
            ("Buse", "Kurt", "+905550000009", None, plan_yearly, -45, MembershipStatus.ACTIVE, Decimal("12000.00"), "inactive_retention"),
            ("Oğuz", "Aksoy", "+905550000010", None, plan_quarterly, -15, MembershipStatus.FROZEN, Decimal("3900.00"), "frozen"),
            ("Deniz", "Arı", "+905550000011", None, plan_monthly, -5, MembershipStatus.ACTIVE, Decimal("1500.00"), "checked_out_today"),
            ("Hakan", "Polat", "+905550000012", None, plan_student, -12, MembershipStatus.ACTIVE, Decimal("1100.00"), "checked_out_today"),
            ("İrem", "Güneş", "+905550000013", None, plan_yearly, -60, MembershipStatus.ACTIVE, Decimal("9000.00"), "checked_out_today"),
            ("Tolga", "Yıldız", "+905550000014", None, plan_monthly, -8, MembershipStatus.ACTIVE, Decimal("0.00"), "unpaid_debt"),
        ]

        created_members = []
        for idx, (fn, ln, phone, u_obj, plan, start_off, ms_status, paid_amt, scenario) in enumerate(member_specs):
            m, _ = Member.objects.get_or_create(
                tenant=tenant,
                phone=phone,
                defaults={
                    "user": u_obj,
                    "first_name": fn,
                    "last_name": ln,
                    "email": f"uye{idx+1}@demo.local",
                },
            )
            created_members.append((m, scenario))

            start_d = today + timedelta(days=start_off)
            end_d = start_d + timedelta(days=plan.duration_days)
            target_branch = branch_studio if idx in (2, 5, 11) else branch_main
            ms, ms_created = Membership.objects.get_or_create(
                tenant=tenant,
                member=m,
                plan=plan,
                defaults={
                    "branch": target_branch,
                    "status": ms_status,
                    "start_date": start_d,
                    "end_date": end_d,
                },
            )
            if ms_created:
                LedgerEntry.objects.create(
                    tenant=tenant,
                    member=m,
                    membership=ms,
                    entry_type=LedgerEntryType.MEMBERSHIP_CHARGE,
                    direction=LedgerDirection.DEBIT,
                    amount=plan.price,
                    description=f"Üyelik paketi: {plan.name}",
                )
                if paid_amt > Decimal("0.00"):
                    process_payment(
                        tenant=tenant,
                        member=m,
                        membership=ms,
                        amount=paid_amt,
                        method=PaymentMethod.POS if idx % 2 == 0 else PaymentMethod.CASH,
                        idempotency_key=f"seed-pay-{phone}",
                        note="Başlangıç tahsilatı",
                    )

            # Attendance scenarios
            if scenario == "checked_in_now" and not CheckInEvent.objects.filter(
                tenant=tenant, member=m, status=CheckInStatus.CHECKED_IN
            ).exists():
                CheckInEvent.objects.create(
                    tenant=tenant,
                    branch=branch_main,
                    member=m,
                    status=CheckInStatus.CHECKED_IN,
                    checked_in_at=now - timedelta(minutes=35),
                    expected_checkout_at=now + timedelta(minutes=85),
                )
            elif scenario == "checked_out_today" and not CheckInEvent.objects.filter(
                tenant=tenant, member=m, checked_in_at__date=today
            ).exists():
                CheckInEvent.objects.create(
                    tenant=tenant,
                    branch=branch_main,
                    member=m,
                    status=CheckInStatus.CHECKED_OUT,
                    checked_in_at=now - timedelta(hours=3),
                    expected_checkout_at=now - timedelta(hours=1),
                    checked_out_at=now - timedelta(hours=2),
                )

        # Today's TimeSlots + Realistic Bookings
        slot_hours = [(8, 9), (10, 11), (12, 13), (18, 19), (19, 20), (20, 21)]
        slots = []
        for start_h, end_h in slot_hours:
            s, _ = TimeSlot.objects.get_or_create(
                tenant=tenant,
                branch=branch_main,
                slot_date=today,
                start_time=time(start_h, 0),
                defaults={"end_time": time(end_h, 0), "max_capacity": branch_main.max_capacity},
            )
            slots.append(s)

        # Seed bookings on 18:00 slot
        evening_slot = slots[3]
        for m, _ in created_members[:5]:
            ms = Membership.objects.filter(tenant=tenant, member=m, status=MembershipStatus.ACTIVE).first()
            if ms and not Booking.objects.filter(tenant=tenant, time_slot=evening_slot, member=m).exists():
                Booking.objects.create(
                    tenant=tenant, time_slot=evening_slot, member=m, membership=ms, status=BookingStatus.CONFIRMED
                )
                evening_slot.reserved_count += 1
        evening_slot.save(update_fields=["reserved_count", "updated_at"])

        # Exercises & Workout Programs
        ex_names = [
            ("Bench Press", MuscleGroup.CHEST, "Barbell"),
            ("Barbell Squat", MuscleGroup.LEGS, "Barbell"),
            ("Lat Pulldown", MuscleGroup.BACK, "Cable"),
            ("Shoulder Press", MuscleGroup.SHOULDERS, "Dumbbell"),
            ("Romanian Deadlift", MuscleGroup.LEGS, "Barbell"),
            ("Plank", MuscleGroup.CORE, "Vücut Ağırlığı"),
        ]
        exercises = []
        for name, mg, eq in ex_names:
            ex, _ = Exercise.objects.get_or_create(
                tenant=tenant, name=name, defaults={"muscle_group": mg, "equipment": eq}
            )
            exercises.append(ex)

        ayse = created_members[0][0]
        if not WorkoutProgram.objects.filter(tenant=tenant, member=ayse).exists():
            prog = WorkoutProgram.objects.create(
                tenant=tenant,
                member=ayse,
                title="Tüm Vücut Güç & Kondisyon",
                start_date=today - timedelta(days=5),
                end_date=today + timedelta(days=25),
            )
            WorkoutProgramItem.objects.create(
                tenant=tenant, program=prog, exercise=exercises[0], day_of_week=today.isoweekday(), sets=3, reps="10-12"
            )
            WorkoutProgramItem.objects.create(
                tenant=tenant, program=prog, exercise=exercises[2], day_of_week=today.isoweekday(), sets=3, reps="12"
            )
            ProgressMeasurement.objects.create(
                tenant=tenant, member=ayse, measured_date=today - timedelta(days=10), weight_kg=Decimal("61.50"), is_private=False
            )

        # Group Classes
        for title, sh, eh in [("Akşam Pilates", 18, 19), ("HIIT Kardiyo", 19, 20), ("Yoga Akışı", 20, 21)]:
            GroupClassSession.objects.get_or_create(
                tenant=tenant,
                branch=branch_main,
                title=title,
                class_date=today,
                defaults={
                    "instructor": trainer_profile,
                    "start_time": time(sh, 0),
                    "end_time": time(eh, 0),
                    "max_capacity": 20,
                },
            )

        # Operations: Equipment, Maintenance, Lockers
        eq1, _ = EquipmentAsset.objects.get_or_create(
            tenant=tenant, branch=branch_main, name="Koşu Bandı #1", defaults={"serial_number": "KB-001", "status": EquipmentStatus.ACTIVE}
        )
        eq2, _ = EquipmentAsset.objects.get_or_create(
            tenant=tenant, branch=branch_main, name="Koşu Bandı #2", defaults={"serial_number": "KB-002", "status": EquipmentStatus.OUT_OF_ORDER}
        )
        MaintenanceTicket.objects.get_or_create(
            tenant=tenant, equipment=eq2, defaults={"reported_by": owner_user, "description": "Motor kayışı ses yapıyor."}
        )
        for num in ("D-101", "D-102", "D-103", "D-104"):
            Locker.objects.get_or_create(
                tenant=tenant,
                branch=branch_main,
                locker_number=num,
                defaults={"status": LockerStatus.AVAILABLE},
            )

        # Mini POS Products & E-Wallets
        for p_name, p_cat, p_price, p_stock in [
            ("Protein Shake", ProductCategory.DRINK, Decimal("85.00"), 24),
            ("Doğal Kaynak Suyu 0.5L", ProductCategory.DRINK, Decimal("15.00"), 120),
            ("BCAA Enerji İçeceği", ProductCategory.SUPPLEMENT, Decimal("70.00"), 18),
            ("GymPilot Mikrofiber Havlu", ProductCategory.GEAR, Decimal("140.00"), 15),
        ]:
            Product.objects.get_or_create(
                tenant=tenant,
                name=p_name,
                defaults={"category": p_cat, "price": p_price, "stock_quantity": p_stock},
            )
        topup_wallet(tenant=tenant, member=ayse, amount=Decimal("250.00"), idempotency_key="seed-wallet-ayse")

        # CRM Leads & Support Tickets
        for fn, ph, stg in [
            ("Berkay Tunç", "+905321110001", LeadStage.NEW),
            ("Melis Kaya", "+905321110002", LeadStage.TRIAL),
            ("Serkan Öz", "+905321110003", LeadStage.OFFERED),
        ]:
            Lead.objects.get_or_create(
                tenant=tenant, phone=ph, defaults={"full_name": fn, "stage": stg, "branch": branch_main}
            )
        SupportTicket.objects.get_or_create(
            tenant=tenant,
            subject="Akşam saatleri yoğunluk hk.",
            defaults={"member": ayse, "created_by": member_user, "description": "18:00 sonrası ek pilates seansı açılabilir mi?"},
        )

        # 20 Days of Realistic Historical Check-ins & Payments for Dashboard Charts
        hist_hours = [8, 10, 12, 18, 19, 20, 18, 19]
        active_pool = [m for m, sc in created_members if sc not in ("inactive_retention", "frozen")]
        if not PaymentTransaction.objects.filter(
            tenant=tenant, idempotency_key="hist-pay-day-1"
        ).exists():
            for days_ago in range(1, 21):
                day_d = today - timedelta(days=days_ago)
                # Daily check-ins across peak hours for both branches
                daily_visits = 4 + (days_ago % 5)
                for v_idx in range(daily_visits):
                    h = hist_hours[(days_ago + v_idx) % len(hist_hours)]
                    dt_local = timezone.make_aware(
                        datetime.combine(day_d, time(h, (v_idx * 11) % 55))
                    )
                    visit_branch = branch_studio if v_idx % 3 == 0 else branch_main
                    visit_member = active_pool[(days_ago + v_idx) % len(active_pool)]
                    CheckInEvent.objects.create(
                        tenant=tenant,
                        branch=visit_branch,
                        member=visit_member,
                        status=CheckInStatus.CHECKED_OUT,
                        checked_in_at=dt_local,
                        expected_checkout_at=dt_local + timedelta(minutes=90),
                        checked_out_at=dt_local + timedelta(minutes=75),
                    )

                # Historical payment per day so 7-day & 30-day revenue chart is rich
                pay_member = active_pool[days_ago % len(active_pool)]
                pay_amt = Decimal(str(1200 + ((days_ago * 450) % 4200)))
                pay_dt = timezone.make_aware(datetime.combine(day_d, time(14, 30)))
                tx, tx_created = process_payment(
                    tenant=tenant,
                    member=pay_member,
                    amount=pay_amt,
                    method=PaymentMethod.POS if days_ago % 2 == 0 else PaymentMethod.CASH,
                    idempotency_key=f"hist-pay-day-{days_ago}",
                    note=f"Geçmiş dönem tahsilat ({day_d.isoformat()})",
                )
                if tx_created:
                    PaymentTransaction.objects.filter(id=tx.id).update(created_at=pay_dt)

        self.stdout.write(
            self.style.SUCCESS(
                "Zengin demo veri seti (14 üye, 2 şube, 4 paket, 6 slot, 4 ürün, ekipman, CRM) hazır! "
                "Hesaplar: owner_demo / demo1234, coach_demo / demo1234, member_demo / demo1234"
            )
        )
