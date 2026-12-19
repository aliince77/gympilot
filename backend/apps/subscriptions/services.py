from rest_framework import status
from rest_framework.exceptions import APIException
from .models import SubscriptionStatus, TenantSubscription


class PlanQuotaError(APIException):
    status_code = status.HTTP_403_FORBIDDEN
    default_code = "PLAN_BRANCH_LIMIT_REACHED"
    default_detail = "Mevcut SaaS paketinizdeki şube limitine ulaştınız."


class FeatureNotInPlanError(APIException):
    status_code = status.HTTP_403_FORBIDDEN
    default_code = "FEATURE_NOT_IN_PLAN"
    default_detail = "Bu özellik mevcut SaaS paketinizde aktif değil."


def ensure_branch_quota(tenant) -> None:
    """Enforces max_branches if the tenant has an active TenantSubscription."""
    sub = TenantSubscription.objects.select_related("plan").filter(tenant=tenant).first()
    if not sub:
        return
    if sub.status in (SubscriptionStatus.CANCELLED,):
        raise PlanQuotaError("Aboneliğiniz aktif değil.")

    current_count = tenant.tenants_branch_set.count()
    if current_count >= sub.plan.max_branches:
        raise PlanQuotaError(
            f"{sub.plan.name} paketi en fazla {sub.plan.max_branches} şubeye izin verir."
        )


def require_feature(tenant, feature_key: str) -> None:
    """Enforces server-side feature flags from the tenant's SaaS plan."""
    sub = TenantSubscription.objects.select_related("plan").filter(tenant=tenant).first()
    if not sub:
        return
    if not sub.plan.features.get(feature_key, False):
        raise FeatureNotInPlanError(
            f"'{feature_key}' özelliği {sub.plan.name} paketinde bulunmuyor."
        )
