from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.members.models import Member
from apps.rbac.models import RoleChoices
from apps.rbac.permissions import HasTenantRole, get_active_tenant_memberships
from .models import (
    EquipmentAsset,
    EquipmentStatus,
    Locker,
    LockerStatus,
    MaintenanceStatus,
    MaintenanceTicket,
    StaffShift,
)
from .serializers import (
    EquipmentAssetSerializer,
    LockerSerializer,
    MaintenanceTicketSerializer,
    StaffShiftSerializer,
)


class ShiftConflictError(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_code = "SHIFT_CONFLICT"
    default_detail = "Personelin bu tarih ve saat aralığında çakışan başka bir vardiyası var."


class StaffShiftListCreateView(generics.ListCreateAPIView):
    """Lists or schedules staff shifts with overlap prevention."""

    serializer_class = StaffShiftSerializer
    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.OWNER, RoleChoices.MANAGER]

    def get_queryset(self):
        get_active_tenant_memberships(self.request)
        return StaffShift.objects.filter(tenant=self.request.tenant)

    def perform_create(self, serializer):
        data = serializer.validated_data
        if data["end_time"] <= data["start_time"]:
            raise ValidationError({"end_time": "Bitiş saati başlangıç saatinden sonra olmalıdır."})

        overlap = StaffShift.objects.filter(
            tenant=self.request.tenant,
            user=data["user"],
            shift_date=data["shift_date"],
            start_time__lt=data["end_time"],
            end_time__gt=data["start_time"],
        ).exists()
        if overlap:
            raise ShiftConflictError()

        serializer.save(tenant=self.request.tenant)


class EquipmentListCreateView(generics.ListCreateAPIView):
    """Lists branch equipment or registers new equipment."""

    serializer_class = EquipmentAssetSerializer
    permission_classes = [HasTenantRole]

    def get_allowed_roles(self):
        if self.request.method == "POST":
            return [RoleChoices.OWNER, RoleChoices.MANAGER]
        return None

    def get_queryset(self):
        get_active_tenant_memberships(self.request)
        return EquipmentAsset.objects.filter(tenant=self.request.tenant)

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)


class MaintenanceTicketListCreateView(generics.ListCreateAPIView):
    """Lists maintenance tickets or allows any member/staff to report an equipment issue."""

    serializer_class = MaintenanceTicketSerializer
    permission_classes = [HasTenantRole]

    def get_queryset(self):
        get_active_tenant_memberships(self.request)
        return MaintenanceTicket.objects.filter(tenant=self.request.tenant)

    @transaction.atomic
    def perform_create(self, serializer):
        equipment = get_object_or_404(
            EquipmentAsset, id=serializer.validated_data["equipment"].id, tenant=self.request.tenant
        )
        equipment.status = EquipmentStatus.OUT_OF_ORDER
        equipment.save(update_fields=["status", "updated_at"])
        serializer.save(tenant=self.request.tenant, reported_by=self.request.user)


class MaintenanceTicketDetailView(generics.RetrieveUpdateAPIView):
    """Updates maintenance ticket status and restores equipment status when resolved."""

    serializer_class = MaintenanceTicketSerializer
    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.OWNER, RoleChoices.MANAGER]
    lookup_url_kwarg = "ticket_id"

    def get_queryset(self):
        get_active_tenant_memberships(self.request)
        return MaintenanceTicket.objects.filter(tenant=self.request.tenant)

    @transaction.atomic
    def perform_update(self, serializer):
        ticket = serializer.save()
        if ticket.status in (MaintenanceStatus.RESOLVED, MaintenanceStatus.CLOSED):
            ticket.equipment.status = EquipmentStatus.ACTIVE
            ticket.equipment.save(update_fields=["status", "updated_at"])


class LockerConflictError(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_code = "LOCKER_NOT_AVAILABLE"
    default_detail = "Seçilen dolap şu anda müsait değil."


class LockerListCreateView(generics.ListCreateAPIView):
    """Lists branch lockers or registers a new locker."""

    serializer_class = LockerSerializer
    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.RECEPTION]

    def get_queryset(self):
        get_active_tenant_memberships(self.request)
        return Locker.objects.filter(tenant=self.request.tenant)

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)


class LockerAssignView(APIView):
    """Atomically assigns an available locker to a member."""

    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.RECEPTION]

    @transaction.atomic
    def post(self, request, locker_id):
        locker = get_object_or_404(
            Locker.objects.select_for_update(), id=locker_id, tenant=request.tenant
        )
        if locker.status != LockerStatus.AVAILABLE:
            raise LockerConflictError()

        member_id = request.data.get("member_id")
        if not member_id:
            raise ValidationError({"member_id": "member_id zorunludur."})
        member = get_object_or_404(Member, id=member_id, tenant=request.tenant)

        locker.status = LockerStatus.ASSIGNED
        locker.assigned_member = member
        locker.assigned_at = timezone.now()
        locker.save(update_fields=["status", "assigned_member", "assigned_at", "updated_at"])
        return Response(LockerSerializer(locker).data, status=status.HTTP_200_OK)


class LockerReleaseView(APIView):
    """Releases an assigned locker back to available."""

    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.RECEPTION]

    @transaction.atomic
    def post(self, request, locker_id):
        locker = get_object_or_404(
            Locker.objects.select_for_update(), id=locker_id, tenant=request.tenant
        )
        locker.status = LockerStatus.AVAILABLE
        locker.assigned_member = None
        locker.assigned_at = None
        locker.save(update_fields=["status", "assigned_member", "assigned_at", "updated_at"])
        return Response(LockerSerializer(locker).data, status=status.HTTP_200_OK)
