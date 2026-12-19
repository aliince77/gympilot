from celery import shared_task
from .services import run_auto_checkout


@shared_task
def auto_checkout_expired_events_task() -> int:
    """Periodic task to close stale check-ins past expected_checkout_at."""
    return run_auto_checkout()
