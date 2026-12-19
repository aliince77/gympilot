from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.exceptions import PermissionDenied
from apps.rbac.models import RoleChoices
from apps.rbac.permissions import (
    HasTenantRole,
    get_active_tenant_memberships,
    user_has_branch_access,
)
from apps.subscriptions.services import ensure_branch_quota
from .models import Branch
from .serializers import BranchSerializer


class BranchListCreateView(generics.ListCreateAPIView):
    """Lists branches for active tenant members or creates a new branch (Owner only)."""

    serializer_class = BranchSerializer
    permission_classes = [HasTenantRole]

    def get_allowed_roles(self):
        if self.request.method == "POST":
            return [RoleChoices.OWNER]
        return None  # Any active role in the tenant may list branches

    def get_queryset(self):
        memberships = get_active_tenant_memberships(self.request)
        qs = Branch.objects.filter(tenant=self.request.tenant).order_by("name")

        if any(m.role == RoleChoices.OWNER for m in memberships):
            return qs

        assigned_ids = set()
        has_unscoped = False
        for m in memberships:
            branch_ids = list(m.branches.values_list("id", flat=True))
            if not branch_ids:
                has_unscoped = True
            else:
                assigned_ids.update(branch_ids)

        if has_unscoped:
            return qs
        return qs.filter(id__in=assigned_ids)

    def perform_create(self, serializer):
        ensure_branch_quota(self.request.tenant)
        serializer.save(tenant=self.request.tenant)


class BranchDetailView(generics.RetrieveUpdateAPIView):
    """Retrieves or updates a branch within the active tenant."""

    serializer_class = BranchSerializer
    permission_classes = [HasTenantRole]
    lookup_url_kwarg = "branch_id"

    def get_allowed_roles(self):
        if self.request.method in ("PUT", "PATCH"):
            return [RoleChoices.OWNER, RoleChoices.MANAGER]
        return None

    def get_object(self):
        memberships = get_active_tenant_memberships(self.request)
        branch = get_object_or_404(
            Branch,
            id=self.kwargs["branch_id"],
            tenant=self.request.tenant,
        )
        if not user_has_branch_access(memberships, branch.id):
            raise PermissionDenied("Bu şubeye erişim yetkiniz yok.")
        return branch
