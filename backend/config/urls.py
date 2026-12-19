from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include("apps.core.urls")),
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/branches/", include("apps.tenants.urls")),
    path("api/v1/members/", include("apps.members.urls")),
    path("api/v1/memberships/", include("apps.memberships.urls")),
    path("api/v1/billing/", include("apps.billing.urls")),
    path("api/v1/booking/", include("apps.booking.urls")),
    path("api/v1/attendance/", include("apps.attendance.urls")),
    path("api/v1/audit/", include("apps.audit.urls")),
    path("api/v1/workouts/", include("apps.workouts.urls")),
    path("api/v1/trainers/", include("apps.trainers.urls")),
    path("api/v1/operations/", include("apps.operations.urls")),
    path("api/v1/crm/", include("apps.crm.urls")),
    path("api/v1/analytics/", include("apps.analytics_ai.urls")),
    path("api/v1/subscriptions/", include("apps.subscriptions.urls")),
    path("api/v1/nutrition/", include("apps.nutrition.urls")),
    path("api/v1/notifications/", include("apps.notifications.urls")),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
