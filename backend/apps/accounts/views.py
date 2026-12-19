from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.members.models import Member
from apps.rbac.models import TenantMembership
from apps.rbac.permissions import get_active_tenant_memberships
from apps.trainers.models import TrainerProfile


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


class ProfileDetailUpdateView(APIView):
    """Allows members and trainers to view and enrich their own profile details."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        get_active_tenant_memberships(request)
        member = Member.objects.filter(tenant=request.tenant, user=request.user).first()
        trainer = TrainerProfile.objects.filter(tenant=request.tenant, user=request.user).first()
        return Response(
            {
                "username": request.user.username,
                "first_name": request.user.first_name,
                "last_name": request.user.last_name,
                "email": request.user.email,
                "phone": member.phone if member else "",
                "specialties": trainer.specialties if trainer else "",
                "bio": trainer.bio if trainer else "",
                "has_member_profile": member is not None,
                "has_trainer_profile": trainer is not None,
            }
        )

    def put(self, request):
        get_active_tenant_memberships(request)
        data = request.data
        user = request.user
        for field in ("first_name", "last_name", "email"):
            if field in data:
                setattr(user, field, str(data[field]).strip())
        user.save(update_fields=["first_name", "last_name", "email"])

        member = Member.objects.filter(tenant=request.tenant, user=user).first()
        if member:
            member.first_name = user.first_name or member.first_name
            member.last_name = user.last_name or member.last_name
            if "email" in data:
                member.email = user.email
            if "phone" in data and str(data["phone"]).strip():
                member.phone = str(data["phone"]).strip()
            member.save()

        trainer = TrainerProfile.objects.filter(tenant=request.tenant, user=user).first()
        if trainer:
            if "specialties" in data:
                trainer.specialties = str(data["specialties"]).strip()
            if "bio" in data:
                trainer.bio = str(data["bio"]).strip()
            trainer.save()

        return self.get(request)
