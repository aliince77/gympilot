from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.rbac.models import TenantMembership


class MeView(APIView):
    """Returns authenticated user profile and active multi-tenant role assignments."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        memberships = (
            TenantMembership.objects.select_related("tenant")
            .prefetch_related("branches")
            .filter(user=request.user, is_active=True, tenant__is_active=True)
        )
        tenants_data = [
            {
                "tenant_id": str(m.tenant_id),
                "tenant_name": m.tenant.name,
                "tenant_slug": m.tenant.slug,
                "role": m.role,
                "branch_ids": [str(b.id) for b in m.branches.all()],
            }
            for m in memberships
        ]
        return Response(
            {
                "id": request.user.id,
                "username": request.user.username,
                "email": request.user.email,
                "first_name": request.user.first_name,
                "last_name": request.user.last_name,
                "is_superuser": request.user.is_superuser,
                "tenants": tenants_data,
            }
        )
