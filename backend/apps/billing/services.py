from decimal import Decimal
from django.db import transaction
from django.db.models import Sum
from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError
from .models import (
    LedgerDirection,
    LedgerEntry,
    LedgerEntryType,
    PaymentMethod,
    PaymentStatus,
    PaymentTransaction,
    Product,
    WalletTransaction,
    WalletTxType,
)


class OutOfStockError(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_code = "OUT_OF_STOCK"
    default_detail = "Yetersiz ürün stoğu."


class InsufficientWalletError(APIException):
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    default_code = "INSUFFICIENT_WALLET_BALANCE"
    default_detail = "Yetersiz e-cüzdan bakiyesi."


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


def get_wallet_balance(tenant, member) -> Decimal:
    """Computes member's current e-wallet balance."""
    qs = WalletTransaction.objects.filter(tenant=tenant, member=member)
    credits = (
        qs.filter(tx_type__in=[WalletTxType.TOPUP, WalletTxType.REFUND]).aggregate(
            total=Sum("amount")
        )["total"]
        or Decimal("0.00")
    )
    debits = (
        qs.filter(tx_type=WalletTxType.PURCHASE).aggregate(total=Sum("amount"))["total"]
        or Decimal("0.00")
    )
    return credits - debits


@transaction.atomic
def topup_wallet(
    *, tenant, member, amount: Decimal, idempotency_key: str, note: str = ""
) -> tuple[WalletTransaction, bool]:
    """Tops up a member's e-wallet idempotently."""
    existing = WalletTransaction.objects.filter(
        tenant=tenant, idempotency_key=idempotency_key
    ).first()
    if existing:
        return existing, False
    if amount <= Decimal("0.00"):
        raise ValidationError({"amount": "Yükleme tutarı sıfırdan büyük olmalıdır."})

    tx = WalletTransaction.objects.create(
        tenant=tenant,
        member=member,
        tx_type=WalletTxType.TOPUP,
        amount=amount,
        description=note or "E-Cüzdan bakiye yükleme",
        idempotency_key=idempotency_key,
    )
    return tx, True


@transaction.atomic
def process_pos_sale(
    *,
    tenant,
    member,
    product_id,
    quantity: int,
    payment_source: str,
    idempotency_key: str,
) -> dict:
    """Atomically deducts product stock and charges wallet or records cash/POS payment."""
    if quantity <= 0:
        raise ValidationError({"quantity": "Adet 0'dan büyük olmalıdır."})

    if payment_source == "wallet":
        existing_w = WalletTransaction.objects.filter(
            tenant=tenant, idempotency_key=idempotency_key
        ).first()
        if existing_w:
            return {
                "product_id": str(product_id),
                "total_amount": str(existing_w.amount),
                "payment_source": "wallet",
                "wallet_balance": str(get_wallet_balance(tenant, member)),
                "idempotent_replay": True,
            }
    else:
        existing_p = PaymentTransaction.objects.filter(
            tenant=tenant, idempotency_key=idempotency_key
        ).first()
        if existing_p:
            return {
                "product_id": str(product_id),
                "total_amount": str(existing_p.amount),
                "payment_source": payment_source,
                "wallet_balance": str(get_wallet_balance(tenant, member)),
                "idempotent_replay": True,
            }

    product = Product.objects.select_for_update().get(id=product_id, tenant=tenant, is_active=True)
    if product.stock_quantity < quantity:
        raise OutOfStockError(f"'{product.name}' için yeterli stok yok (kalan: {product.stock_quantity}).")

    total_amount = product.price * Decimal(quantity)

    if payment_source == "wallet":
        current_balance = get_wallet_balance(tenant, member)
        if current_balance < total_amount:
            raise InsufficientWalletError(
                f"Yetersiz e-cüzdan bakiyesi (mevcut: {current_balance} TL, tutar: {total_amount} TL)."
            )
        WalletTransaction.objects.create(
            tenant=tenant,
            member=member,
            tx_type=WalletTxType.PURCHASE,
            amount=total_amount,
            description=f"POS Satış: {product.name} x{quantity}",
            idempotency_key=idempotency_key,
        )
    else:
        method = PaymentMethod.CASH if payment_source == "cash" else PaymentMethod.POS
        record_ledger_entry(
            tenant=tenant,
            member=member,
            entry_type=LedgerEntryType.ADJUSTMENT,
            direction=LedgerDirection.DEBIT,
            amount=total_amount,
            description=f"POS Ürün Satışı: {product.name} x{quantity}",
        )
        process_payment(
            tenant=tenant,
            member=member,
            amount=total_amount,
            method=method,
            idempotency_key=idempotency_key,
            note=f"POS: {product.name} x{quantity}",
        )

    product.stock_quantity -= quantity
    product.save(update_fields=["stock_quantity", "updated_at"])

    return {
        "product_id": str(product.id),
        "product_name": product.name,
        "quantity": quantity,
        "total_amount": str(total_amount),
        "remaining_stock": product.stock_quantity,
        "payment_source": payment_source,
        "wallet_balance": str(get_wallet_balance(tenant, member)),
        "idempotent_replay": False,
    }
