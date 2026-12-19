from rest_framework import serializers
from .models import Lead, SupportTicket


class LeadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lead
        fields = [
            "id",
            "branch",
            "full_name",
            "phone",
            "email",
            "stage",
            "notes",
            "marketing_consent",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class SupportTicketSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupportTicket
        fields = [
            "id",
            "member",
            "created_by",
            "assigned_to",
            "subject",
            "description",
            "status",
            "created_at",
        ]
        read_only_fields = ["id", "created_by", "created_at"]
