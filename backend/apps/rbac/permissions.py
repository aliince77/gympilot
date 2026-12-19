from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import BasePermission
from apps.tenants.models import Tenant
from .models import RoleChoices, TenantMembership


def get_active_tenant_memberships(request):
    """Resolve and cache active TenantMembership queryset for X-Tenant-ID."""
    if hasattr(request, "_cached_tenant_memberships"):
        return request._cached_tenant_memberships

    tenant_id = request.headers.get("X-Tenant-ID")
    if not tenant_id:
        raise ValidationError({"X-Tenant-ID": "X-Tenant-ID başlığı zorunludur."})

    if not request.user or not request.user.is_authenticated:
        raise PermissionDenied("Kimlik doğrulaması gerekli.")

    # Super Admin has no default access to tenant operational/member data (SEC-02).
    memberships = list(
        TenantMembership.objects.select_related("tenant")
        .prefetch_related("branches")
        .filter(
            user=request.user,
            tenant_id=tenant_id,
            tenant__is_active=True,
            is_active=True,
        )
    )
    if not memberships:
        raise PermissionDenied("Bu işletmeye erişim yetkiniz yok.")

    request.tenant = memberships[0].tenant
    request._cached_tenant_memberships = memberships
    return memberships


class HasTenantRole(BasePermission):
    """Checks X-Tenant-ID membership and optionally restricts to allowed_roles on the view."""

    def has_permission(self, request, view):
        memberships = get_active_tenant_memberships(request)
        allowed_roles = getattr(view, "allowed_roles", None)
        if callable(getattr(view, "get_allowed_roles", None)):
            allowed_roles = view.get_allowed_roles()

        if not allowed_roles:
            return True

        user_roles = {m.role for m in memberships}
        if not user_roles.intersection(set(allowed_roles)):
            raise PermissionDenied("Bu işlem için yeterli rol yetkiniz yok.")
        return True


def user_has_branch_access(memberships, branch_id) -> bool:
    """Owners/Accountants with empty branches access all; others require explicit or empty scope."""
    for m in memberships:
        if m.role == RoleChoices.OWNER:
            return True
        assigned_ids = set(m.branches.values_list("id", flat=True))
        if not assigned_ids or branch_id in assigned_ids:
            return True
    return False
