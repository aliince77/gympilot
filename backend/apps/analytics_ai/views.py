from datetime import date
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.members.models import Member
from apps.notifications.models import NotificationCategory, NotificationChannel
from apps.notifications.services import send_notification
from apps.rbac.models import RoleChoices
from apps.rbac.permissions import HasTenantRole
from apps.subscriptions.services import require_feature
from apps.tenants.models import Branch
from .services import (
    answer_member_ai_query,
    get_business_kpi_summary,
    get_business_period_overview,
    get_inactive_members_for_retention,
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


class RetentionInactiveMembersView(APIView):
    """Lists active members who haven't checked in for `days` (default 14)."""

    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.RECEPTION]

    def get(self, request):
        days_str = request.query_params.get("days", "14")
        try:
            days = max(1, int(days_str))
        except ValueError:
            raise ValidationError({"days": "days pozitif bir tam sayı olmalıdır."})

        branch_id = request.query_params.get("branch_id")
        branch = (
            get_object_or_404(Branch, id=branch_id, tenant=request.tenant) if branch_id else None
        )
        items = get_inactive_members_for_retention(
            tenant=request.tenant, branch=branch, inactive_days=days
        )
        return Response({"inactive_days": days, "count": len(items), "members": items})


class RetentionNudgeSerializer(serializers.Serializer):
    member_id = serializers.UUIDField()


class RetentionNudgeView(APIView):
    """Sends a deduplicated 'We miss you' retention check-in notification."""

    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.RECEPTION]

    def post(self, request):
        serializer = RetentionNudgeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        member = get_object_or_404(
            Member, id=serializer.validated_data["member_id"], tenant=request.tenant
        )
        today_str = timezone.now().date().isoformat()
        log, created = send_notification(
            tenant=request.tenant,
            member=member,
            category=NotificationCategory.TRANSACTIONAL,
            channel=NotificationChannel.IN_APP,
            title="Sizi Salonda Görmeyi Özledik",
            body="Antrenman programınızı güncellemek veya sakin saat önerisi almak için buradayız.",
            dedup_key=f"retention:{member.id}:{today_str}",
        )
        return Response(
            {"sent": created, "notification_id": str(log.id), "status": log.status},
            status=status.HTTP_200_OK,
        )


class BusinessPeriodOverviewView(APIView):
    """Returns period-filtered (today/week/month/custom) KPI totals and chart series."""

    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.ACCOUNTANT]

    def get(self, request):
        period = request.query_params.get("period", "week")
        branch_id = request.query_params.get("branch_id")
        branch = (
            get_object_or_404(Branch, id=branch_id, tenant=request.tenant) if branch_id else None
        )
        s_str = request.query_params.get("start_date")
        e_str = request.query_params.get("end_date")
        s_date = date.fromisoformat(s_str) if s_str else None
        e_date = date.fromisoformat(e_str) if e_str else None

        return Response(
            get_business_period_overview(
                tenant=request.tenant,
                branch=branch,
                period=period,
                start_date=s_date,
                end_date=e_date,
            ),
            status=status.HTTP_200_OK,
        )
