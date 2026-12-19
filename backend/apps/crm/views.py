from rest_framework import generics
from apps.members.models import Member
from apps.rbac.models import RoleChoices
from apps.rbac.permissions import HasTenantRole, get_active_tenant_memberships
from .models import Lead, SupportTicket
from .serializers import LeadSerializer, SupportTicketSerializer

CRM_STAFF_ROLES = {RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.RECEPTION}


class LeadListCreateView(generics.ListCreateAPIView):
    """Lists or creates CRM leads (staff only)."""

    serializer_class = LeadSerializer
    permission_classes = [HasTenantRole]
    allowed_roles = list(CRM_STAFF_ROLES)

    def get_queryset(self):
        get_active_tenant_memberships(self.request)
        return Lead.objects.filter(tenant=self.request.tenant)

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)


class LeadDetailView(generics.RetrieveUpdateAPIView):
    """Updates lead stage or notes."""

    serializer_class = LeadSerializer
    permission_classes = [HasTenantRole]
    allowed_roles = list(CRM_STAFF_ROLES)
    lookup_url_kwarg = "lead_id"

    def get_queryset(self):
        get_active_tenant_memberships(self.request)
        return Lead.objects.filter(tenant=self.request.tenant)


class SupportTicketListCreateView(generics.ListCreateAPIView):
    """Lists or creates support tickets (members see only their own)."""

    serializer_class = SupportTicketSerializer
    permission_classes = [HasTenantRole]
    allowed_roles = list(CRM_STAFF_ROLES | {RoleChoices.MEMBER})

    def get_queryset(self):
        memberships = get_active_tenant_memberships(self.request)
        qs = SupportTicket.objects.filter(tenant=self.request.tenant)
        if any(m.role in CRM_STAFF_ROLES for m in memberships):
            return qs
        return qs.filter(created_by=self.request.user)

    def perform_create(self, serializer):
        member = Member.objects.filter(tenant=self.request.tenant, user=self.request.user).first()
        serializer.save(
            tenant=self.request.tenant,
            created_by=self.request.user,
            member=serializer.validated_data.get("member") or member,
        )


class SupportTicketDetailView(generics.RetrieveUpdateAPIView):
    """Updates support ticket status or assignee (staff only)."""

    serializer_class = SupportTicketSerializer
    permission_classes = [HasTenantRole]
    allowed_roles = list(CRM_STAFF_ROLES)
    lookup_url_kwarg = "ticket_id"

    def get_queryset(self):
        get_active_tenant_memberships(self.request)
        return SupportTicket.objects.filter(tenant=self.request.tenant)
