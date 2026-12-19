from datetime import date, timedelta
from decimal import Decimal
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.audit.services import log_audit_event
from apps.billing.models import LedgerDirection, LedgerEntryType
from apps.billing.services import record_ledger_entry
from apps.booking.services import cancel_overlapping_bookings_for_freeze
from apps.members.models import Member
from apps.rbac.models import RoleChoices
from apps.rbac.permissions import HasTenantRole, get_active_tenant_memberships
from apps.tenants.models import Branch
from .models import Membership, MembershipFreeze, MembershipPlan, MembershipStatus
from .serializers import (
    FreezeMembershipSerializer,
    MembershipPlanSerializer,
    MembershipSerializer,
    UpgradeMembershipSerializer,
)


class MembershipPlanListCreateView(generics.ListCreateAPIView):
    """Lists or creates membership plans for the active tenant."""

    serializer_class = MembershipPlanSerializer
    permission_classes = [HasTenantRole]

    def get_allowed_roles(self):
        if self.request.method == "POST":
            return [RoleChoices.OWNER, RoleChoices.MANAGER]
        return None

    def get_queryset(self):
        get_active_tenant_memberships(self.request)
        return MembershipPlan.objects.filter(tenant=self.request.tenant, is_active=True).order_by("price")

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)


class MembershipCreateView(APIView):
    """Creates a membership and records the initial DEBIT charge on the member's ledger."""

    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.RECEPTION]

    @transaction.atomic
    def post(self, request):
        serializer = MembershipSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        member = get_object_or_404(Member, id=data["member"].id, tenant=request.tenant)
        plan = get_object_or_404(MembershipPlan, id=data["plan"].id, tenant=request.tenant, is_active=True)

        branch = data.get("branch")
        if branch:
            branch = get_object_or_404(Branch, id=branch.id, tenant=request.tenant)

        start_date = data["start_date"]
        end_date = start_date + timedelta(days=plan.duration_days)

        membership = Membership.objects.create(
            tenant=request.tenant,
            member=member,
            plan=plan,
            branch=branch,
            status=MembershipStatus.ACTIVE,
            start_date=start_date,
            end_date=end_date,
            remaining_entries=plan.entry_limit,
        )

        if plan.price > Decimal("0.00"):
            record_ledger_entry(
                tenant=request.tenant,
                member=member,
                membership=membership,
                entry_type=LedgerEntryType.MEMBERSHIP_CHARGE,
                direction=LedgerDirection.DEBIT,
                amount=plan.price,
                description=f"Üyelik paketi: {plan.name}",
            )

        return Response(MembershipSerializer(membership).data, status=status.HTTP_201_CREATED)


class MembershipFreezeView(APIView):
    """Freezes an active membership and extends end_date by the freeze duration."""

    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.MEMBER]

    @transaction.atomic
    def post(self, request, membership_id):
        memberships = get_active_tenant_memberships(request)
        membership = get_object_or_404(
            Membership.objects.select_for_update(),
            id=membership_id,
            tenant=request.tenant,
        )

        staff_roles = {RoleChoices.OWNER, RoleChoices.MANAGER}
        if not any(m.role in staff_roles for m in memberships):
            if membership.member.user_id != request.user.id:
                raise PermissionDenied("Başka bir üyenin üyeliğini donduramazsınız.")

        if membership.status != MembershipStatus.ACTIVE:
            raise ValidationError({"status": "Yalnızca aktif üyelikler dondurulabilir."})

        serializer = FreezeMembershipSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        start_date = serializer.validated_data["start_date"]
        end_date = serializer.validated_data["end_date"]
        if end_date < start_date:
            raise ValidationError({"end_date": "Bitiş tarihi başlangıç tarihinden önce olamaz."})

        days_extended = (end_date - start_date).days + 1
        membership.status = MembershipStatus.FROZEN
        membership.end_date = membership.end_date + timedelta(days=days_extended)
        membership.save(update_fields=["status", "end_date", "updated_at"])

        MembershipFreeze.objects.create(
            tenant=request.tenant,
            membership=membership,
            start_date=start_date,
            end_date=end_date,
            days_extended=days_extended,
            reason=serializer.validated_data["reason"],
        )

        cancelled_booking_ids = cancel_overlapping_bookings_for_freeze(
            tenant=request.tenant,
            membership=membership,
            start_date=start_date,
            end_date=end_date,
        )
        log_audit_event(
            tenant=request.tenant,
            actor=request.user,
            action="membership.frozen",
            target_type="Membership",
            target_id=membership.id,
            metadata={
                "days_extended": days_extended,
                "cancelled_bookings_count": len(cancelled_booking_ids),
            },
        )

        return Response(
            {
                "membership_id": str(membership.id),
                "status": membership.status,
                "new_end_date": membership.end_date.isoformat(),
                "days_extended": days_extended,
                "cancelled_bookings_count": len(cancelled_booking_ids),
                "cancelled_booking_ids": cancelled_booking_ids,
            },
            status=status.HTTP_200_OK,
        )


class MembershipUpgradeView(APIView):
    """Upgrades an active membership to a new plan and charges the positive price difference."""

    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.RECEPTION]

    @transaction.atomic
    def post(self, request, membership_id):
        old_membership = get_object_or_404(
            Membership.objects.select_for_update().select_related("plan", "member"),
            id=membership_id,
            tenant=request.tenant,
        )
        if old_membership.status != MembershipStatus.ACTIVE:
            raise ValidationError({"status": "Yalnızca aktif üyelikler yükseltilebilir."})

        serializer = UpgradeMembershipSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        new_plan = get_object_or_404(
            MembershipPlan,
            id=serializer.validated_data["new_plan_id"],
            tenant=request.tenant,
            is_active=True,
        )
        start_date = serializer.validated_data.get("start_date", date.today())

        old_membership.status = MembershipStatus.TRANSFERRED
        old_membership.save(update_fields=["status", "updated_at"])

        new_membership = Membership.objects.create(
            tenant=request.tenant,
            member=old_membership.member,
            plan=new_plan,
            branch=old_membership.branch,
            status=MembershipStatus.ACTIVE,
            start_date=start_date,
            end_date=start_date + timedelta(days=new_plan.duration_days),
            remaining_entries=new_plan.entry_limit,
        )

        price_diff = new_plan.price - old_membership.plan.price
        if price_diff > Decimal("0.00"):
            record_ledger_entry(
                tenant=request.tenant,
                member=old_membership.member,
                membership=new_membership,
                entry_type=LedgerEntryType.UPGRADE_CHARGE,
                direction=LedgerDirection.DEBIT,
                amount=price_diff,
                description=f"Paket yükseltme farkı: {old_membership.plan.name} -> {new_plan.name}",
            )

        return Response(MembershipSerializer(new_membership).data, status=status.HTTP_201_CREATED)
