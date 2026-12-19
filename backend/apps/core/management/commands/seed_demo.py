from datetime import date, time, timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from apps.billing.models import LedgerDirection, LedgerEntry, LedgerEntryType
from apps.booking.models import TimeSlot
from apps.members.models import Member
from apps.memberships.models import Membership, MembershipPlan, MembershipStatus
from apps.rbac.models import RoleChoices, TenantMembership
from apps.tenants.models import Branch, Tenant

User = get_user_model()


class Command(BaseCommand):
    help = "Idempotent demo data seeder for GymPilot local testing."

    @transaction.atomic
    def handle(self, *args, **options):
        tenant, _ = Tenant.objects.get_or_create(
            slug="demo-club",
            defaults={"name": "GymPilot Demo Club", "is_active": True},
        )
        branch, _ = Branch.objects.get_or_create(
            tenant=tenant,
            name="Merkez Şube",
            defaults={"max_capacity": 60, "auto_checkout_minutes": 120},
        )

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

        member_profile, _ = Member.objects.get_or_create(
            tenant=tenant,
            phone="+905550000001",
            defaults={
                "user": member_user,
                "first_name": "Ayşe",
                "last_name": "Demir",
                "email": "member@demo.local",
            },
        )

        plan, _ = MembershipPlan.objects.get_or_create(
            tenant=tenant,
            name="Aylık Standart",
            defaults={"duration_days": 30, "price": Decimal("1500.00")},
        )

        today = date.today()
        membership, ms_created = Membership.objects.get_or_create(
            tenant=tenant,
            member=member_profile,
            plan=plan,
            status=MembershipStatus.ACTIVE,
            defaults={
                "branch": branch,
                "start_date": today,
                "end_date": today + timedelta(days=plan.duration_days),
            },
        )
        if ms_created:
            LedgerEntry.objects.create(
                tenant=tenant,
                member=member_profile,
                membership=membership,
                entry_type=LedgerEntryType.MEMBERSHIP_CHARGE,
                direction=LedgerDirection.DEBIT,
                amount=plan.price,
                description=f"Üyelik paketi: {plan.name}",
            )

        slot_hours = [(9, 10), (18, 19), (19, 20), (20, 21)]
        for start_h, end_h in slot_hours:
            TimeSlot.objects.get_or_create(
                tenant=tenant,
                branch=branch,
                slot_date=today,
                start_time=time(start_h, 0),
                defaults={"end_time": time(end_h, 0), "max_capacity": branch.max_capacity},
            )

        self.stdout.write(
            self.style.SUCCESS(
                "Demo veri hazır! Kullanıcılar: owner_demo / demo1234 ve member_demo / demo1234"
            )
        )
