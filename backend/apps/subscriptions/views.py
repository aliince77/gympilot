from django.shortcuts import get_object_or_404
from rest_framework import generics, serializers, status
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.tenants.models import Tenant
from .models import SaasPlan, SubscriptionStatus, TenantSubscription


class SaasPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = SaasPlan
        fields = ["id", "tier", "name", "max_branches", "features"]


class AssignSubscriptionSerializer(serializers.Serializer):
    tenant_id = serializers.UUIDField()
    plan_tier = serializers.CharField()
    status = serializers.ChoiceField(
        choices=SubscriptionStatus.choices, default=SubscriptionStatus.ACTIVE
    )
    current_period_end = serializers.DateField()


class TenantSubscriptionSerializer(serializers.ModelSerializer):
    plan_tier = serializers.CharField(source="plan.tier", read_only=True)

    class Meta:
        model = TenantSubscription
        fields = ["id", "tenant_id", "plan_tier", "status", "current_period_end"]


class SaasPlanListCreateView(generics.ListCreateAPIView):
    """Super Admin endpoint to manage SaaS plans."""

    serializer_class = SaasPlanSerializer
    permission_classes = [IsAdminUser]
    queryset = SaasPlan.objects.all().order_by("max_branches")


class AssignTenantSubscriptionView(APIView):
    """Super Admin endpoint to assign/upgrade/downgrade a tenant plan without deleting data."""

    permission_classes = [IsAdminUser]

    def post(self, request):
        serializer = AssignSubscriptionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        tenant = get_object_or_404(Tenant, id=data["tenant_id"])
        plan = get_object_or_404(SaasPlan, tier=data["plan_tier"])

        sub, _ = TenantSubscription.objects.update_or_create(
            tenant=tenant,
            defaults={
                "plan": plan,
                "status": data["status"],
                "current_period_end": data["current_period_end"],
            },
        )
        return Response(TenantSubscriptionSerializer(sub).data, status=status.HTTP_200_OK)
