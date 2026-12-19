from rest_framework import serializers
from .models import EquipmentAsset, MaintenanceTicket, StaffShift


class StaffShiftSerializer(serializers.ModelSerializer):
    class Meta:
        model = StaffShift
        fields = [
            "id",
            "branch",
            "user",
            "shift_date",
            "start_time",
            "end_time",
            "role_label",
            "notes",
        ]


class EquipmentAssetSerializer(serializers.ModelSerializer):
    class Meta:
        model = EquipmentAsset
        fields = [
            "id",
            "branch",
            "name",
            "brand_model",
            "serial_number",
            "status",
            "last_maintenance_date",
        ]


class MaintenanceTicketSerializer(serializers.ModelSerializer):
    class Meta:
        model = MaintenanceTicket
        fields = [
            "id",
            "equipment",
            "reported_by",
            "assigned_to",
            "description",
            "status",
            "created_at",
        ]
        read_only_fields = ["id", "reported_by", "created_at"]
