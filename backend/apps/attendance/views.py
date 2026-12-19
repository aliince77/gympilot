from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.audit.services import log_audit_event
from apps.booking.models import Booking
from apps.members.models import Member
from apps.rbac.models import RoleChoices
from apps.rbac.permissions import HasTenantRole
from apps.tenants.models import Branch
from .models import CheckInEvent
from .serializers import (
    CheckInEventSerializer,
    CheckInRequestSerializer,
    CheckOutRequestSerializer,
)
from .services import (
    QrReplayError,
    consume_qr_token,
    get_branch_occupancy,
    issue_qr_token,
    perform_check_in,
    perform_check_out,
)


class QrTokenView(APIView):
    """Issues a short-lived single-use QR token for the authenticated member."""

    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.MEMBER, RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.RECEPTION]

    def post(self, request):
        member = Member.objects.filter(tenant=request.tenant, user=request.user).first()
        if not member:
            raise PermissionDenied("QR kodu üretmek için bağlı bir üye profiliniz olmalıdır.")
        return Response(issue_qr_token(tenant=request.tenant, member=member), status=status.HTTP_201_CREATED)


class CheckInView(APIView):
    """Checks a member in via single-use QR token or manual reception member_id."""

    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.RECEPTION]

    def post(self, request):
        serializer = CheckInRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        branch = get_object_or_404(Branch, id=data["branch_id"], tenant=request.tenant)
        if data.get("qr_token"):
            try:
                member = consume_qr_token(tenant=request.tenant, nonce=data["qr_token"])
            except QrReplayError:
                log_audit_event(
                    tenant=request.tenant,
                    actor=request.user,
                    action="access.qr_replay_attempt",
                    target_type="Branch",
                    target_id=branch.id,
                )
                raise
        elif data.get("member_id"):
            member = get_object_or_404(Member, id=data["member_id"], tenant=request.tenant)
        else:
            raise ValidationError({"qr_token": "qr_token veya member_id zorunludur."})

        booking = None
        if data.get("booking_id"):
            booking = get_object_or_404(
                Booking, id=data["booking_id"], tenant=request.tenant, member=member
            )

        event = perform_check_in(tenant=request.tenant, branch=branch, member=member, booking=booking)
        log_audit_event(
            tenant=request.tenant,
            actor=request.user,
            action="access.checked_in",
            target_type="CheckInEvent",
            target_id=event.id,
            metadata={"branch_id": str(branch.id), "member_id": str(member.id)},
        )
        return Response(CheckInEventSerializer(event).data, status=status.HTTP_201_CREATED)


class CheckOutView(APIView):
    """Checks a member out."""

    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.RECEPTION]

    def post(self, request):
        serializer = CheckOutRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        event = get_object_or_404(
            CheckInEvent, id=serializer.validated_data["check_in_event_id"], tenant=request.tenant
        )
        updated = perform_check_out(tenant=request.tenant, event=event)
        log_audit_event(
            tenant=request.tenant,
            actor=request.user,
            action="access.checked_out",
            target_type="CheckInEvent",
            target_id=updated.id,
        )
        return Response(CheckInEventSerializer(updated).data, status=status.HTTP_200_OK)


class BranchOccupancyView(APIView):
    """Returns current inside count and estimation status for a branch."""

    permission_classes = [HasTenantRole]

    def get(self, request, branch_id):
        branch = get_object_or_404(Branch, id=branch_id, tenant=request.tenant)
        return Response(get_branch_occupancy(tenant=request.tenant, branch=branch), status=status.HTTP_200_OK)
