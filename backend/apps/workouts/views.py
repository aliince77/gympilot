from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.members.models import Member
from apps.rbac.models import RoleChoices
from apps.rbac.permissions import HasTenantRole, get_active_tenant_memberships
from .models import (
    Exercise,
    ProgressMeasurement,
    ProgressPhoto,
    WorkoutLog,
    WorkoutProgram,
    WorkoutProgramItem,
    WorkoutSetLog,
)
from .serializers import (
    CreateWorkoutLogSerializer,
    CreateWorkoutProgramSerializer,
    ExerciseSerializer,
    ProgressMeasurementSerializer,
    ProgressPhotoSerializer,
    WorkoutLogSerializer,
    WorkoutProgramSerializer,
)

COACH_ROLES = {
    RoleChoices.OWNER,
    RoleChoices.MANAGER,
    RoleChoices.TRAINER,
    RoleChoices.GROUP_INSTRUCTOR,
}


def _resolve_member_for_workout(request, member_id=None) -> Member:
    memberships = get_active_tenant_memberships(request)
    if any(m.role in COACH_ROLES for m in memberships) and member_id:
        return get_object_or_404(Member, id=member_id, tenant=request.tenant)

    member = Member.objects.filter(tenant=request.tenant, user=request.user).first()
    if not member:
        raise PermissionDenied("Üye profili bulunamadı.")
    if member_id and str(member.id) != str(member_id):
        raise PermissionDenied("Başka bir üye adına işlem yapamazsınız.")
    return member


class ExerciseListCreateView(generics.ListCreateAPIView):
    """Lists or creates tenant-scoped exercises."""

    serializer_class = ExerciseSerializer
    permission_classes = [HasTenantRole]

    def get_allowed_roles(self):
        if self.request.method == "POST":
            return list(COACH_ROLES)
        return None

    def get_queryset(self):
        get_active_tenant_memberships(self.request)
        return Exercise.objects.filter(tenant=self.request.tenant)

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)


class WorkoutProgramListCreateView(APIView):
    """Lists assigned workout programs or assigns a new versioned program."""

    permission_classes = [HasTenantRole]

    def get_allowed_roles(self):
        return list(COACH_ROLES | {RoleChoices.MEMBER})

    def get(self, request):
        memberships = get_active_tenant_memberships(request)
        qs = WorkoutProgram.objects.prefetch_related("items__exercise").filter(
            tenant=request.tenant
        )
        if not any(m.role in COACH_ROLES for m in memberships):
            member = Member.objects.filter(tenant=request.tenant, user=request.user).first()
            if not member:
                return Response([], status=status.HTTP_200_OK)
            qs = qs.filter(member=member)
        return Response(WorkoutProgramSerializer(qs, many=True).data)

    @transaction.atomic
    def post(self, request):
        memberships = get_active_tenant_memberships(request)
        if not any(m.role in COACH_ROLES for m in memberships):
            raise PermissionDenied("Program oluşturmak için eğitmen veya yönetici yetkisi gerekir.")

        serializer = CreateWorkoutProgramSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        member = get_object_or_404(Member, id=data["member_id"], tenant=request.tenant)
        latest_version = (
            WorkoutProgram.objects.filter(tenant=request.tenant, member=member)
            .order_by("-version")
            .values_list("version", flat=True)
            .first()
            or 0
        )

        program = WorkoutProgram.objects.create(
            tenant=request.tenant,
            member=member,
            title=data["title"],
            version=latest_version + 1,
            start_date=data["start_date"],
            end_date=data.get("end_date"),
        )
        for item in data["items"]:
            exercise = get_object_or_404(Exercise, id=item["exercise_id"], tenant=request.tenant)
            WorkoutProgramItem.objects.create(
                tenant=request.tenant,
                program=program,
                exercise=exercise,
                day_of_week=item["day_of_week"],
                sets=item["sets"],
                reps=item["reps"],
                rest_seconds=item["rest_seconds"],
                order=item["order"],
            )

        program.refresh_from_db()
        return Response(WorkoutProgramSerializer(program).data, status=status.HTTP_201_CREATED)


class WorkoutLogListCreateView(APIView):
    """Records or lists member workout session logs."""

    permission_classes = [HasTenantRole]
    allowed_roles = list(COACH_ROLES | {RoleChoices.MEMBER})

    def get(self, request):
        memberships = get_active_tenant_memberships(request)
        qs = WorkoutLog.objects.prefetch_related("set_logs__exercise").filter(
            tenant=request.tenant
        )
        if not any(m.role in COACH_ROLES for m in memberships):
            member = Member.objects.filter(tenant=request.tenant, user=request.user).first()
            if not member:
                return Response([], status=status.HTTP_200_OK)
            qs = qs.filter(member=member)
        return Response(WorkoutLogSerializer(qs, many=True).data)

    @transaction.atomic
    def post(self, request):
        serializer = CreateWorkoutLogSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        member = _resolve_member_for_workout(request, data.get("member_id"))
        program = None
        if data.get("program_id"):
            program = get_object_or_404(
                WorkoutProgram, id=data["program_id"], tenant=request.tenant, member=member
            )

        log = WorkoutLog.objects.create(
            tenant=request.tenant,
            member=member,
            program=program,
            logged_date=data["logged_date"],
            notes=data["notes"],
        )
        for s in data["set_logs"]:
            exercise = get_object_or_404(Exercise, id=s["exercise_id"], tenant=request.tenant)
            WorkoutSetLog.objects.create(
                tenant=request.tenant,
                workout_log=log,
                exercise=exercise,
                set_number=s["set_number"],
                reps_completed=s["reps_completed"],
                weight_kg=s["weight_kg"],
                rpe=s.get("rpe"),
            )

        log.refresh_from_db()
        return Response(WorkoutLogSerializer(log).data, status=status.HTTP_201_CREATED)


class ProgressMeasurementListCreateView(generics.ListCreateAPIView):
    """Records or lists body progress measurements; private records hidden from staff."""

    serializer_class = ProgressMeasurementSerializer
    permission_classes = [HasTenantRole]
    allowed_roles = list(COACH_ROLES | {RoleChoices.MEMBER})

    def get_queryset(self):
        memberships = get_active_tenant_memberships(self.request)
        qs = ProgressMeasurement.objects.filter(tenant=self.request.tenant)
        if any(m.role in COACH_ROLES for m in memberships):
            return qs.filter(is_private=False)
        member = Member.objects.filter(tenant=self.request.tenant, user=self.request.user).first()
        if not member:
            return qs.none()
        return qs.filter(member=member)

    def perform_create(self, serializer):
        member_obj = serializer.validated_data.get("member")
        member = _resolve_member_for_workout(
            self.request, member_obj.id if member_obj else None
        )
        serializer.save(tenant=self.request.tenant, member=member)


class ProgressPhotoListCreateView(generics.ListCreateAPIView):
    """Uploads or lists timestamped progress photos; private photos hidden from staff."""

    serializer_class = ProgressPhotoSerializer
    permission_classes = [HasTenantRole]
    allowed_roles = list(COACH_ROLES | {RoleChoices.MEMBER})
    parser_classes = [MultiPartParser, FormParser]

    def get_queryset(self):
        memberships = get_active_tenant_memberships(self.request)
        qs = ProgressPhoto.objects.filter(tenant=self.request.tenant)
        if any(m.role in COACH_ROLES for m in memberships):
            return qs.filter(is_private=False)
        member = Member.objects.filter(tenant=self.request.tenant, user=self.request.user).first()
        if not member:
            return qs.none()
        return qs.filter(member=member)

    def perform_create(self, serializer):
        member_obj = serializer.validated_data.get("member")
        member = _resolve_member_for_workout(
            self.request, member_obj.id if member_obj else None
        )
        serializer.save(tenant=self.request.tenant, member=member)
