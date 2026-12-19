from .models import AuditLog


def log_audit_event(
    *,
    tenant=None,
    actor=None,
    action: str,
    target_type: str,
    target_id: str,
    metadata: dict | None = None,
) -> AuditLog:
    """Records an immutable audit event."""
    user = actor if (actor is not None and getattr(actor, "is_authenticated", False)) else None
    return AuditLog.objects.create(
        tenant=tenant,
        actor=user,
        action=action,
        target_type=target_type,
        target_id=str(target_id),
        metadata=metadata or {},
    )
