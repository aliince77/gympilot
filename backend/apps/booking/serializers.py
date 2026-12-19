from rest_framework import serializers
from .models import Booking, TimeSlot, WaitlistEntry


class TimeSlotSerializer(serializers.ModelSerializer):
    available_spots = serializers.IntegerField(read_only=True)
    density_label = serializers.CharField(read_only=True)

    class Meta:
        model = TimeSlot
        fields = [
            "id",
            "branch",
            "slot_date",
            "start_time",
            "end_time",
            "max_capacity",
            "walkin_reserved",
            "reserved_count",
            "available_spots",
            "density_label",
        ]
        read_only_fields = ["id", "reserved_count", "available_spots", "density_label"]


class CreateBookingSerializer(serializers.Serializer):
    time_slot_id = serializers.UUIDField()
    member_id = serializers.UUIDField(required=False)


class BookingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Booking
        fields = ["id", "time_slot_id", "member_id", "membership_id", "status", "created_at"]


class CreateWaitlistSerializer(serializers.Serializer):
    time_slot_id = serializers.UUIDField()
    member_id = serializers.UUIDField(required=False)


class WaitlistEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = WaitlistEntry
        fields = ["id", "time_slot_id", "member_id", "status", "invited_at", "expires_at", "created_at"]
