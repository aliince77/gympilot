from datetime import date
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.members.models import Member
from apps.rbac.models import RoleChoices
from apps.rbac.permissions import HasTenantRole
from apps.subscriptions.services import require_feature
from apps.tenants.models import Branch
from .services import (
    answer_member_ai_query,
    get_business_kpi_summary,
    predict_slot_density,
)


class AiCoachQuerySerializer(serializers.Serializer):
    question = serializers.CharField(max_length=500)


class BusinessKpiSummaryView(APIView):
    """Returns real-data business KPIs for Owner, Manager, or Accountant."""

    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.ACCOUNTANT]

    def get(self, request):
        branch_id = request.query_params.get("branch_id")
        branch = None
        if branch_id:
            branch = get_object_or_404(Branch, id=branch_id, tenant=request.tenant)

        date_param = request.query_params.get("date")
        target_date = date.fromisoformat(date_param) if date_param else None
        return Response(
            get_business_kpi_summary(tenant=request.tenant, branch=branch, target_date=target_date),
            status=status.HTTP_200_OK,
        )


class BranchDensityForecastView(APIView):
    """Predicts density from historical check-ins or returns 'yeterli veri yok'."""

    permission_classes = [HasTenantRole]

    def get(self, request, branch_id):
        branch = get_object_or_404(Branch, id=branch_id, tenant=request.tenant)
        date_str = request.query_params.get("date")
        hour_str = request.query_params.get("hour")
        if not hour_str:
            raise ValidationError({"hour": "hour parametresi (0-23) zorunludur."})
        try:
            hour = int(hour_str)
            if not (0 <= hour <= 23):
                raise ValueError
        except ValueError:
            raise ValidationError({"hour": "hour 0 ile 23 arasında olmalıdır."})

        target_date = date.fromisoformat(date_str) if date_str else timezone.now().date()
        return Response(
            predict_slot_density(
                tenant=request.tenant, branch=branch, target_date=target_date, hour=hour
            ),
            status=status.HTTP_200_OK,
        )


class AiCoachView(APIView):
    """Member-scoped AI Coach QA grounded in authorized member data."""

    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.MEMBER, RoleChoices.OWNER, RoleChoices.MANAGER]

    def post(self, request):
        require_feature(request.tenant, "ai_coach")
        serializer = AiCoachQuerySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        member = Member.objects.filter(tenant=request.tenant, user=request.user).first()
        if not member:
            raise PermissionDenied("AI Coach için bağlı bir üye profiliniz olmalıdır.")

        result = answer_member_ai_query(
            tenant=request.tenant,
            member=member,
            question=serializer.validated_data["question"],
        )
        return Response(result, status=status.HTTP_200_OK)
