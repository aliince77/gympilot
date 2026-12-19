from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.members.models import Member
from apps.rbac.models import RoleChoices
from apps.rbac.permissions import HasTenantRole, get_active_tenant_memberships
from .models import DietPlan, MemberNutritionProfile
from .serializers import (
    DietPlanSerializer,
    MemberNutritionProfileSerializer,
    SelectMealSerializer,
    SuggestMealSerializer,
)
from .services import generate_diet_plan, select_meal_for_plan, suggest_meal_for_slot

COACH_ROLES = {RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.TRAINER}


def _get_own_member(request) -> Member:
    member = Member.objects.filter(tenant=request.tenant, user=request.user).first()
    if not member:
        raise PermissionDenied("Beslenme motoru için bağlı bir üye profiliniz olmalıdır.")
    return member


class NutritionProfileView(APIView):
    """Gets or updates the authenticated member's nutrition profile."""

    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.MEMBER, RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.TRAINER]

    def get(self, request):
        member = _get_own_member(request)
        profile, _ = MemberNutritionProfile.objects.get_or_create(
            tenant=request.tenant, member=member
        )
        return Response(MemberNutritionProfileSerializer(profile).data)

    def put(self, request):
        member = _get_own_member(request)
        profile, _ = MemberNutritionProfile.objects.get_or_create(
            tenant=request.tenant, member=member
        )
        serializer = MemberNutritionProfileSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class GenerateDietPlanView(APIView):
    """Generates a personalized DietPlan based on the member's profile."""

    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.MEMBER, RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.TRAINER]

    def post(self, request):
        member = _get_own_member(request)
        profile, _ = MemberNutritionProfile.objects.get_or_create(
            tenant=request.tenant, member=member
        )
        if request.data:
            serializer = MemberNutritionProfileSerializer(profile, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            profile = serializer.save()

        plan = generate_diet_plan(tenant=request.tenant, profile=profile)
        return Response(DietPlanSerializer(plan).data, status=status.HTTP_201_CREATED)


class DietPlanListView(APIView):
    """Lists member's diet plans; staff only see plans if profile.is_private is False."""

    permission_classes = [HasTenantRole]
    allowed_roles = list(COACH_ROLES | {RoleChoices.MEMBER})

    def get(self, request):
        memberships = get_active_tenant_memberships(request)
        qs = DietPlan.objects.filter(tenant=request.tenant)
        if any(m.role in COACH_ROLES for m in memberships):
            qs = qs.filter(member__nutrition_profile__is_private=False)
        else:
            member = _get_own_member(request)
            qs = qs.filter(member=member)
        return Response(DietPlanSerializer(qs, many=True).data)


class SuggestMealView(APIView):
    """Returns workout-program-aware meal suggestions for 'Bu öğlen/akşam ne yesem?'."""

    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.MEMBER, RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.TRAINER]

    def post(self, request):
        member = _get_own_member(request)
        serializer = SuggestMealSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = suggest_meal_for_slot(
            tenant=request.tenant,
            member=member,
            meal_slot=serializer.validated_data["meal_slot"],
            exclude_names=serializer.validated_data.get("exclude_names", []),
        )
        return Response(result, status=status.HTTP_200_OK)


class SelectMealView(APIView):
    """Saves the member's chosen meal into their active DietPlan."""

    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.MEMBER, RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.TRAINER]

    def post(self, request):
        member = _get_own_member(request)
        serializer = SelectMealSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        plan = select_meal_for_plan(
            tenant=request.tenant,
            member=member,
            meal_slot=data["meal_slot"],
            meal_name=data["meal_name"],
            estimated_calories=data.get("estimated_calories"),
        )
        return Response(DietPlanSerializer(plan).data, status=status.HTTP_200_OK)
