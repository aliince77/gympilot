from rest_framework import generics
from apps.rbac.models import RoleChoices
from apps.rbac.permissions import HasTenantRole, get_active_tenant_memberships
from .models import AuditLog
from .serializers import AuditLogSerializer


class AuditLogListView(generics.ListAPIView):
    """Lists recent audit log events for the active tenant (Owner/Manager only)."""

    serializer_class = AuditLogSerializer
    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.OWNER, RoleChoices.MANAGER]

    def get_queryset(self):
        get_active_tenant_memberships(self.request)
        return AuditLog.objects.select_related("actor").filter(tenant=self.request.tenant)
