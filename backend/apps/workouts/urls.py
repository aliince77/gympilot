from django.urls import path
from .views import (
    ExerciseListCreateView,
    ProgressMeasurementListCreateView,
    ProgressPhotoListCreateView,
    WorkoutLogListCreateView,
    WorkoutProgramListCreateView,
)

urlpatterns = [
    path("exercises/", ExerciseListCreateView.as_view(), name="exercise-list-create"),
    path("programs/", WorkoutProgramListCreateView.as_view(), name="program-list-create"),
    path("logs/", WorkoutLogListCreateView.as_view(), name="workout-log-list-create"),
    path("progress/", ProgressMeasurementListCreateView.as_view(), name="progress-list-create"),
    path("progress-photos/", ProgressPhotoListCreateView.as_view(), name="progress-photos"),
]
