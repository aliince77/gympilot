from rest_framework import serializers
from .models import Membership, MembershipPlan


class MembershipPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = MembershipPlan
        fields = [
            "id",
            "tenant_id",
            "name",
            "duration_days",
            "price",
            "currency",
            "entry_limit",
            "is_active",
            "created_at",
        ]
        read_only_fields = ["id", "tenant_id", "created_at"]


class MembershipSerializer(serializers.ModelSerializer):
    class Meta:
        model = Membership
        fields = [
            "id",
            "tenant_id",
            "member",
            "plan",
            "branch",
            "status",
            "start_date",
            "end_date",
            "remaining_entries",
            "created_at",
        ]
        read_only_fields = ["id", "tenant_id", "status", "end_date", "remaining_entries", "created_at"]


class FreezeMembershipSerializer(serializers.Serializer):
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    reason = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class UpgradeMembershipSerializer(serializers.Serializer):
    new_plan_id = serializers.UUIDField()
    start_date = serializers.DateField(required=False)
