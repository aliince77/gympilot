from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.members.models import Member
from apps.rbac.models import RoleChoices
from apps.rbac.permissions import HasTenantRole, get_active_tenant_memberships
from apps.tenants.models import Branch
from .models import (
    GroupClassAttendance,
    GroupClassSession,
    PTPackage,
    PTSession,
    TrainerProfile,
)
from .serializers import (
    CreatePTSessionSerializer,
    GroupClassAttendanceSerializer,
    GroupClassSessionSerializer,
    MarkClassAttendanceSerializer,
    PTPackageSerializer,
    PTSessionSerializer,
    TrainerProfileSerializer,
)
from .services import cancel_pt_session, enroll_in_group_class, schedule_pt_session

STAFF_COACH_ROLES = {
    RoleChoices.OWNER,
    RoleChoices.MANAGER,
    RoleChoices.RECEPTION,
    RoleChoices.TRAINER,
    RoleChoices.GROUP_INSTRUCTOR,
}


class TrainerListCreateView(generics.ListCreateAPIView):
    """Lists active trainers or registers a trainer profile."""

    serializer_class = TrainerProfileSerializer
    permission_classes = [HasTenantRole]

    def get_allowed_roles(self):
        if self.request.method == "POST":
            return [RoleChoices.OWNER, RoleChoices.MANAGER]
        return None

    def get_queryset(self):
        get_active_tenant_memberships(self.request)
        return TrainerProfile.objects.select_related("user").filter(
            tenant=self.request.tenant, is_active=True
        )

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)


class PTPackageListCreateView(generics.ListCreateAPIView):
    """Lists or sells PT session packages."""

    serializer_class = PTPackageSerializer
    permission_classes = [HasTenantRole]

    def get_allowed_roles(self):
        if self.request.method == "POST":
            return [RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.RECEPTION]
        return list(STAFF_COACH_ROLES | {RoleChoices.MEMBER})

    def get_queryset(self):
        memberships = get_active_tenant_memberships(self.request)
        qs = PTPackage.objects.filter(tenant=self.request.tenant)
        if any(m.role in STAFF_COACH_ROLES for m in memberships):
            return qs
        member = Member.objects.filter(tenant=self.request.tenant, user=self.request.user).first()
        return qs.filter(member=member) if member else qs.none()

    def perform_create(self, serializer):
        total = serializer.validated_data["total_sessions"]
        serializer.save(tenant=self.request.tenant, remaining_sessions=total)


class PTSessionCreateView(APIView):
    """Schedules a 1-on-1 PT session with trainer conflict & balance validation."""

    permission_classes = [HasTenantRole]
    allowed_roles = list(STAFF_COACH_ROLES | {RoleChoices.MEMBER})

    def post(self, request):
        serializer = CreatePTSessionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        branch = get_object_or_404(Branch, id=data["branch_id"], tenant=request.tenant)
        pkg = get_object_or_404(PTPackage, id=data["pt_package_id"], tenant=request.tenant)

        memberships = get_active_tenant_memberships(request)
        if not any(m.role in STAFF_COACH_ROLES for m in memberships):
            if pkg.member.user_id != request.user.id:
                raise PermissionDenied("Başka bir üyenin PT paketini kullanamazsınız.")

        session = schedule_pt_session(
            tenant=request.tenant,
            pt_package_id=pkg.id,
            branch=branch,
            session_date=data["session_date"],
            start_time=data["start_time"],
            end_time=data["end_time"],
        )
        return Response(PTSessionSerializer(session).data, status=status.HTTP_201_CREATED)


class PTSessionCancelView(APIView):
    """Cancels a scheduled PT session and refunds 1 session."""

    permission_classes = [HasTenantRole]
    allowed_roles = list(STAFF_COACH_ROLES | {RoleChoices.MEMBER})

    def post(self, request, session_id):
        memberships = get_active_tenant_memberships(request)
        pt_session = get_object_or_404(PTSession, id=session_id, tenant=request.tenant)
        if not any(m.role in STAFF_COACH_ROLES for m in memberships):
            if pt_session.member.user_id != request.user.id:
                raise PermissionDenied("Başka bir üyenin PT seansını iptal edemezsiniz.")

        updated = cancel_pt_session(tenant=request.tenant, pt_session=pt_session)
        return Response(PTSessionSerializer(updated).data, status=status.HTTP_200_OK)


class GroupClassListCreateView(generics.ListCreateAPIView):
    """Lists or creates group fitness classes."""

    serializer_class = GroupClassSessionSerializer
    permission_classes = [HasTenantRole]

    def get_allowed_roles(self):
        if self.request.method == "POST":
            return [RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.GROUP_INSTRUCTOR]
        return None

    def get_queryset(self):
        get_active_tenant_memberships(self.request)
        return GroupClassSession.objects.filter(tenant=self.request.tenant)

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)


class GroupClassEnrollView(APIView):
    """Enrolls the authenticated member into a group class."""

    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.MEMBER, RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.RECEPTION]

    def post(self, request, class_id):
        member_id = request.data.get("member_id")
        memberships = get_active_tenant_memberships(request)
        if any(m.role in STAFF_COACH_ROLES for m in memberships) and member_id:
            member = get_object_or_404(Member, id=member_id, tenant=request.tenant)
        else:
            member = Member.objects.filter(tenant=request.tenant, user=request.user).first()
            if not member:
                raise PermissionDenied("Üye profili bulunamadı.")

        attendance = enroll_in_group_class(
            tenant=request.tenant, class_session_id=class_id, member=member
        )
        return Response(GroupClassAttendanceSerializer(attendance).data, status=status.HTTP_201_CREATED)


class GroupClassAttendanceMarkView(APIView):
    """Allows group instructor or staff to mark member attendance."""

    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.GROUP_INSTRUCTOR]

    def post(self, request, class_id):
        serializer = MarkClassAttendanceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        class_session = get_object_or_404(GroupClassSession, id=class_id, tenant=request.tenant)
        attendance = get_object_or_404(
            GroupClassAttendance,
            tenant=request.tenant,
            class_session=class_session,
            member_id=serializer.validated_data["member_id"],
        )
        attendance.status = serializer.validated_data["status"]
        attendance.save(update_fields=["status", "updated_at"])
        return Response(GroupClassAttendanceSerializer(attendance).data, status=status.HTTP_200_OK)
