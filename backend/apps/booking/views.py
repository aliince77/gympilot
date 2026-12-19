from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.audit.services import log_audit_event
from apps.members.models import Member
from apps.rbac.models import RoleChoices
from apps.rbac.permissions import HasTenantRole, get_active_tenant_memberships
from apps.tenants.models import Branch
from .models import Booking, TimeSlot, WaitlistEntry, WaitlistStatus
from .serializers import (
    BookingSerializer,
    CreateBookingSerializer,
    CreateWaitlistSerializer,
    TimeSlotSerializer,
    WaitlistEntrySerializer,
)
from .services import (
    MembershipWindowError,
    accept_waitlist_invite,
    cancel_booking,
    create_booking,
    find_valid_membership_for_date,
)


def _resolve_target_member(request, member_id=None) -> Member:
    memberships = get_active_tenant_memberships(request)
    staff_roles = {RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.RECEPTION}
    if any(m.role in staff_roles for m in memberships) and member_id:
        return get_object_or_404(Member, id=member_id, tenant=request.tenant)

    member = Member.objects.filter(tenant=request.tenant, user=request.user).first()
    if not member:
        raise PermissionDenied("Üye profili bulunamadı.")
    if member_id and str(member.id) != str(member_id):
        raise PermissionDenied("Başka bir üye adına işlem yapamazsınız.")
    return member


class BranchSlotListCreateView(generics.ListCreateAPIView):
    """Lists time slots for a branch (filtered by ?date=) or creates a new slot."""

    serializer_class = TimeSlotSerializer
    permission_classes = [HasTenantRole]

    def get_allowed_roles(self):
        if self.request.method == "POST":
            return [RoleChoices.OWNER, RoleChoices.MANAGER]
        return None

    def get_queryset(self):
        get_active_tenant_memberships(self.request)
        branch = get_object_or_404(Branch, id=self.kwargs["branch_id"], tenant=self.request.tenant)
        qs = TimeSlot.objects.filter(tenant=self.request.tenant, branch=branch)
        slot_date = self.request.query_params.get("date")
        if slot_date:
            qs = qs.filter(slot_date=slot_date)
        return qs

    def perform_create(self, serializer):
        branch = get_object_or_404(Branch, id=self.kwargs["branch_id"], tenant=self.request.tenant)
        serializer.save(tenant=self.request.tenant, branch=branch)


class BookingCreateView(APIView):
    """Creates an atomic booking for a TimeSlot."""

    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.RECEPTION, RoleChoices.MEMBER]

    def post(self, request):
        serializer = CreateBookingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        member = _resolve_target_member(request, serializer.validated_data.get("member_id"))
        slot = get_object_or_404(TimeSlot, id=serializer.validated_data["time_slot_id"], tenant=request.tenant)
        booking = create_booking(tenant=request.tenant, member=member, time_slot_id=slot.id)
        log_audit_event(
            tenant=request.tenant,
            actor=request.user,
            action="booking.created",
            target_type="Booking",
            target_id=booking.id,
            metadata={"time_slot_id": str(slot.id), "member_id": str(member.id)},
        )
        return Response(BookingSerializer(booking).data, status=status.HTTP_201_CREATED)


class BookingCancelView(APIView):
    """Cancels a booking and triggers waitlist promotion."""

    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.RECEPTION, RoleChoices.MEMBER]

    def post(self, request, booking_id):
        memberships = get_active_tenant_memberships(request)
        booking = get_object_or_404(Booking, id=booking_id, tenant=request.tenant)

        staff_roles = {RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.RECEPTION}
        if not any(m.role in staff_roles for m in memberships):
            if booking.member.user_id != request.user.id:
                raise PermissionDenied("Başka bir üyenin rezervasyonunu iptal edemezsiniz.")

        updated = cancel_booking(tenant=request.tenant, booking=booking)
        log_audit_event(
            tenant=request.tenant,
            actor=request.user,
            action="booking.cancelled",
            target_type="Booking",
            target_id=updated.id,
            metadata={"time_slot_id": str(updated.time_slot_id)},
        )
        return Response(BookingSerializer(updated).data, status=status.HTTP_200_OK)


class WaitlistCreateView(APIView):
    """Adds a member to a TimeSlot waitlist."""

    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.RECEPTION, RoleChoices.MEMBER]

    def post(self, request):
        serializer = CreateWaitlistSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        member = _resolve_target_member(request, serializer.validated_data.get("member_id"))
        slot = get_object_or_404(TimeSlot, id=serializer.validated_data["time_slot_id"], tenant=request.tenant)

        membership = find_valid_membership_for_date(request.tenant, member, slot.slot_date)
        if not membership:
            raise MembershipWindowError()

        if WaitlistEntry.objects.filter(
            tenant=request.tenant,
            time_slot=slot,
            member=member,
            status__in=[WaitlistStatus.WAITING, WaitlistStatus.INVITED],
        ).exists():
            raise ValidationError({"waitlist": "Bu saat için zaten bekleme listesindesiniz."})

        entry = WaitlistEntry.objects.create(
            tenant=request.tenant,
            time_slot=slot,
            member=member,
            membership=membership,
            status=WaitlistStatus.WAITING,
        )
        return Response(WaitlistEntrySerializer(entry).data, status=status.HTTP_201_CREATED)


class WaitlistAcceptView(APIView):
    """Accepts a waitlist invitation and converts it into a confirmed booking."""

    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.RECEPTION, RoleChoices.MEMBER]

    def post(self, request, waitlist_id):
        memberships = get_active_tenant_memberships(request)
        entry = get_object_or_404(WaitlistEntry, id=waitlist_id, tenant=request.tenant)

        staff_roles = {RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.RECEPTION}
        if not any(m.role in staff_roles for m in memberships):
            if entry.member.user_id != request.user.id:
                raise PermissionDenied("Başka bir üyenin bekleme listesi davetini onaylayamazsınız.")

        booking = accept_waitlist_invite(tenant=request.tenant, entry=entry)
        return Response(BookingSerializer(booking).data, status=status.HTTP_201_CREATED)
