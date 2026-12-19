from decimal import Decimal
from django.db import transaction
from django.db.models import Sum
from rest_framework.exceptions import ValidationError
from .models import (
    LedgerDirection,
    LedgerEntry,
    LedgerEntryType,
    PaymentStatus,
    PaymentTransaction,
)


def calculate_member_balance(tenant, member) -> Decimal:
    """Returns net debt balance: sum(DEBIT) - sum(CREDIT)."""
    qs = LedgerEntry.objects.filter(tenant=tenant, member=member)
    debit = qs.filter(direction=LedgerDirection.DEBIT).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
    credit = qs.filter(direction=LedgerDirection.CREDIT).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
    return debit - credit


def record_ledger_entry(
    *,
    tenant,
    member,
    entry_type: str,
    direction: str,
    amount: Decimal,
    description: str,
    membership=None,
    payment=None,
) -> LedgerEntry:
    if amount <= Decimal("0.00"):
        raise ValidationError({"amount": "Tutar sıfırdan büyük olmalıdır."})
    return LedgerEntry.objects.create(
        tenant=tenant,
        member=member,
        membership=membership,
        payment=payment,
        entry_type=entry_type,
        direction=direction,
        amount=amount,
        description=description,
    )


@transaction.atomic
def process_payment(
    *,
    tenant,
    member,
    amount: Decimal,
    method: str,
    idempotency_key: str,
    membership=None,
    note: str = "",
) -> tuple[PaymentTransaction, bool]:
    """Creates payment + credit ledger entry idempotently. Returns (payment, created)."""
    existing = PaymentTransaction.objects.filter(
        tenant=tenant, idempotency_key=idempotency_key
    ).first()
    if existing:
        return existing, False

    if amount <= Decimal("0.00"):
        raise ValidationError({"amount": "Tahsilat tutarı sıfırdan büyük olmalıdır."})

    payment = PaymentTransaction.objects.create(
        tenant=tenant,
        member=member,
        membership=membership,
        amount=amount,
        method=method,
        status=PaymentStatus.SUCCEEDED,
        idempotency_key=idempotency_key,
        note=note,
    )
    record_ledger_entry(
        tenant=tenant,
        member=member,
        membership=membership,
        payment=payment,
        entry_type=LedgerEntryType.PAYMENT,
        direction=LedgerDirection.CREDIT,
        amount=amount,
        description=f"Tahsilat ({method})" + (f" - {note}" if note else ""),
    )
    return payment, True


@transaction.atomic
def refund_payment(
    *,
    tenant,
    payment: PaymentTransaction,
    refund_amount: Decimal,
    idempotency_key: str,
    reason: str = "",
) -> tuple[PaymentTransaction, bool]:
    """Processes full or partial refund idempotently and writes a debit reversal."""
    # Lock payment row to prevent concurrent over-refund
    locked = PaymentTransaction.objects.select_for_update().get(id=payment.id, tenant=tenant)

    # Check if this refund idempotency_key was already processed
    existing_refund_entry = LedgerEntry.objects.filter(
        tenant=tenant,
        payment=locked,
        entry_type=LedgerEntryType.REFUND_REVERSAL,
        description__contains=f"[{idempotency_key}]",
    ).first()
    if existing_refund_entry:
        return locked, False

    refundable = locked.amount - locked.refunded_amount
    if refund_amount <= Decimal("0.00") or refund_amount > refundable:
        raise ValidationError(
            {"amount": f"İade tutarı 0 ile kalan iade edilebilir tutar ({refundable}) arasında olmalıdır."}
        )

    locked.refunded_amount += refund_amount
    locked.status = (
        PaymentStatus.REFUNDED
        if locked.refunded_amount == locked.amount
        else PaymentStatus.PARTIALLY_REFUNDED
    )
    locked.save(update_fields=["refunded_amount", "status", "updated_at"])

    record_ledger_entry(
        tenant=tenant,
        member=locked.member,
        membership=locked.membership,
        payment=locked,
        entry_type=LedgerEntryType.REFUND_REVERSAL,
        direction=LedgerDirection.DEBIT,
        amount=refund_amount,
        description=f"İade ters kaydı [{idempotency_key}]" + (f" - {reason}" if reason else ""),
    )
    return locked, True
