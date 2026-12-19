from rest_framework import serializers
from .models import CheckInEvent


class CheckInEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = CheckInEvent
        fields = [
            "id",
            "branch_id",
            "member_id",
            "booking_id",
            "status",
            "checked_in_at",
            "expected_checkout_at",
            "checked_out_at",
        ]


class CheckInRequestSerializer(serializers.Serializer):
    branch_id = serializers.UUIDField()
    qr_token = serializers.CharField(required=False, allow_blank=False)
    member_id = serializers.UUIDField(required=False)
    booking_id = serializers.UUIDField(required=False, allow_null=True)


class CheckOutRequestSerializer(serializers.Serializer):
    check_in_event_id = serializers.UUIDField()
