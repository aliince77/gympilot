from django.db import IntegrityError
from django.db.models import Q
from rest_framework import generics, status
from rest_framework.response import Response
from apps.rbac.models import RoleChoices
from apps.rbac.permissions import HasTenantRole, get_active_tenant_memberships
from .models import Member
from .serializers import MemberSerializer


class MemberListCreateView(generics.ListCreateAPIView):
    """Lists members or registers a new member with duplicate phone/email check."""

    serializer_class = MemberSerializer
    permission_classes = [HasTenantRole]

    def get_allowed_roles(self):
        if self.request.method == "POST":
            return [RoleChoices.OWNER, RoleChoices.MANAGER, RoleChoices.RECEPTION]
        return [
            RoleChoices.OWNER,
            RoleChoices.MANAGER,
            RoleChoices.RECEPTION,
            RoleChoices.ACCOUNTANT,
            RoleChoices.MEMBER,
        ]

    def get_queryset(self):
        memberships = get_active_tenant_memberships(self.request)
        qs = Member.objects.filter(tenant=self.request.tenant).order_by("-created_at")
        staff_roles = {
            RoleChoices.OWNER,
            RoleChoices.MANAGER,
            RoleChoices.RECEPTION,
            RoleChoices.ACCOUNTANT,
        }
        if any(m.role in staff_roles for m in memberships):
            return qs
        return qs.filter(user=self.request.user)

    def create(self, request, *args, **kwargs):
        get_active_tenant_memberships(request)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        phone = serializer.validated_data["phone"]
        email = serializer.validated_data.get("email", "")
        dup_query = Q(phone=phone)
        if email:
            dup_query |= Q(email=email)

        if Member.objects.filter(tenant=request.tenant).filter(dup_query).exists():
            return Response(
                {
                    "code": "DUPLICATE_MEMBER",
                    "message": "Bu telefon veya e-posta adresi ile kayıtlı bir üye zaten var.",
                    "details": {"phone": phone, "email": email},
                },
                status=status.HTTP_409_CONFLICT,
            )

        try:
            member = serializer.save(tenant=request.tenant)
        except IntegrityError:
            return Response(
                {
                    "code": "DUPLICATE_MEMBER",
                    "message": "Bu telefon veya e-posta adresi ile kayıtlı bir üye zaten var.",
                    "details": None,
                },
                status=status.HTTP_409_CONFLICT,
            )
        return Response(self.get_serializer(member).data, status=status.HTTP_201_CREATED)
