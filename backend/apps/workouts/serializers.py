from rest_framework import serializers
from .models import (
    Exercise,
    ProgressMeasurement,
    ProgressPhoto,
    WorkoutLog,
    WorkoutProgram,
    WorkoutProgramItem,
    WorkoutSetLog,
)


class ExerciseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Exercise
        fields = [
            "id",
            "name",
            "muscle_group",
            "equipment",
            "difficulty",
            "safety_notes",
        ]


class WorkoutProgramItemInputSerializer(serializers.Serializer):
    exercise_id = serializers.UUIDField()
    day_of_week = serializers.IntegerField(min_value=1, max_value=7)
    sets = serializers.IntegerField(min_value=1, default=3)
    reps = serializers.CharField(max_length=32, default="10-12")
    rest_seconds = serializers.IntegerField(min_value=0, default=60)
    order = serializers.IntegerField(min_value=1, default=1)


class WorkoutProgramItemSerializer(serializers.ModelSerializer):
    exercise_name = serializers.CharField(source="exercise.name", read_only=True)

    class Meta:
        model = WorkoutProgramItem
        fields = [
            "id",
            "exercise_id",
            "exercise_name",
            "day_of_week",
            "sets",
            "reps",
            "rest_seconds",
            "order",
        ]


class WorkoutProgramSerializer(serializers.ModelSerializer):
    items = WorkoutProgramItemSerializer(many=True, read_only=True)

    class Meta:
        model = WorkoutProgram
        fields = [
            "id",
            "member",
            "title",
            "version",
            "start_date",
            "end_date",
            "is_active",
            "items",
            "created_at",
        ]


class CreateWorkoutProgramSerializer(serializers.Serializer):
    member_id = serializers.UUIDField()
    title = serializers.CharField(max_length=150)
    start_date = serializers.DateField()
    end_date = serializers.DateField(required=False, allow_null=True)
    items = WorkoutProgramItemInputSerializer(many=True)


class WorkoutSetLogInputSerializer(serializers.Serializer):
    exercise_id = serializers.UUIDField()
    set_number = serializers.IntegerField(min_value=1)
    reps_completed = serializers.IntegerField(min_value=1)
    weight_kg = serializers.DecimalField(max_digits=6, decimal_places=2, default=0)
    rpe = serializers.IntegerField(min_value=1, max_value=10, required=False, allow_null=True)


class WorkoutSetLogSerializer(serializers.ModelSerializer):
    exercise_name = serializers.CharField(source="exercise.name", read_only=True)

    class Meta:
        model = WorkoutSetLog
        fields = ["id", "exercise_id", "exercise_name", "set_number", "reps_completed", "weight_kg", "rpe"]


class WorkoutLogSerializer(serializers.ModelSerializer):
    set_logs = WorkoutSetLogSerializer(many=True, read_only=True)

    class Meta:
        model = WorkoutLog
        fields = ["id", "member_id", "program_id", "logged_date", "notes", "set_logs", "created_at"]


class CreateWorkoutLogSerializer(serializers.Serializer):
    member_id = serializers.UUIDField(required=False)
    program_id = serializers.UUIDField(required=False, allow_null=True)
    logged_date = serializers.DateField()
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    set_logs = WorkoutSetLogInputSerializer(many=True)


class ProgressMeasurementSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProgressMeasurement
        fields = [
            "id",
            "member",
            "measured_date",
            "weight_kg",
            "body_fat_pct",
            "notes",
            "is_private",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]
        extra_kwargs = {"member": {"required": False}}


class ProgressPhotoSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = ProgressPhoto
        fields = [
            "id",
            "member",
            "image",
            "image_url",
            "caption",
            "taken_at",
            "is_private",
            "created_at",
        ]
        read_only_fields = ["id", "image_url", "created_at"]
        extra_kwargs = {"member": {"required": False}, "image": {"write_only": True}}

    def get_image_url(self, obj):
        return obj.image.url if obj.image else ""
