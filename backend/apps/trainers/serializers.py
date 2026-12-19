from rest_framework import serializers
from .models import (
    ClassAttendanceStatus,
    GroupClassAttendance,
    GroupClassSession,
    PTPackage,
    PTSession,
    TrainerProfile,
)


class TrainerProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = TrainerProfile
        fields = ["id", "user", "username", "specialties", "bio", "is_active"]


class PTPackageSerializer(serializers.ModelSerializer):
    class Meta:
        model = PTPackage
        fields = ["id", "member", "trainer", "total_sessions", "remaining_sessions", "expires_at"]
        read_only_fields = ["id", "remaining_sessions"]


class CreatePTSessionSerializer(serializers.Serializer):
    pt_package_id = serializers.UUIDField()
    branch_id = serializers.UUIDField()
    session_date = serializers.DateField()
    start_time = serializers.TimeField()
    end_time = serializers.TimeField()


class PTSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = PTSession
        fields = [
            "id",
            "pt_package_id",
            "trainer_id",
            "member_id",
            "branch_id",
            "session_date",
            "start_time",
            "end_time",
            "status",
        ]


class GroupClassSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = GroupClassSession
        fields = [
            "id",
            "branch",
            "instructor",
            "title",
            "class_date",
            "start_time",
            "end_time",
            "max_capacity",
            "enrolled_count",
        ]
        read_only_fields = ["id", "enrolled_count"]


class GroupClassAttendanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = GroupClassAttendance
        fields = ["id", "class_session_id", "member_id", "status"]


class MarkClassAttendanceSerializer(serializers.Serializer):
    member_id = serializers.UUIDField()
    status = serializers.ChoiceField(
        choices=[ClassAttendanceStatus.ATTENDED, ClassAttendanceStatus.ABSENT]
    )
