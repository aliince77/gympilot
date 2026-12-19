from rest_framework import generics, serializers
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.members.models import Member
from apps.rbac.models import RoleChoices
from apps.rbac.permissions import HasTenantRole, get_active_tenant_memberships
from .models import NotificationLog, NotificationPreference


class NotificationLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationLog
        fields = ["id", "member_id", "category", "channel", "title", "body", "status", "created_at"]


class NotificationPreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationPreference
        fields = ["allow_marketing_email", "allow_marketing_sms", "allow_push"]


class NotificationListView(generics.ListAPIView):
    """Lists notifications for the member (or all tenant notifications for staff)."""

    serializer_class = NotificationLogSerializer
    permission_classes = [HasTenantRole]

    def get_queryset(self):
        memberships = get_active_tenant_memberships(self.request)
        qs = NotificationLog.objects.filter(tenant=self.request.tenant)
        staff_roles = {RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.RECEPTION}
        if any(m.role in staff_roles for m in memberships):
            return qs
        member = Member.objects.filter(tenant=self.request.tenant, user=self.request.user).first()
        return qs.filter(member=member) if member else qs.none()


class NotificationPreferenceView(APIView):
    """Gets or updates the authenticated member's marketing/push preferences."""

    permission_classes = [HasTenantRole]
    allowed_roles = [RoleChoices.MEMBER, RoleChoices.OWNER, RoleChoices.MANAGER]

    def get(self, request):
        member = Member.objects.filter(tenant=request.tenant, user=request.user).first()
        if not member:
            raise PermissionDenied("Üye profili bulunamadı.")
        pref, _ = NotificationPreference.objects.get_or_create(
            tenant=request.tenant, member=member
        )
        return Response(NotificationPreferenceSerializer(pref).data)

    def put(self, request):
        member = Member.objects.filter(tenant=request.tenant, user=request.user).first()
        if not member:
            raise PermissionDenied("Üye profili bulunamadı.")
        pref, _ = NotificationPreference.objects.get_or_create(
            tenant=request.tenant, member=member
        )
        serializer = NotificationPreferenceSerializer(pref, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
