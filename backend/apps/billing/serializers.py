from rest_framework import serializers
from .models import LedgerEntry, PaymentMethod, PaymentTransaction, Product, WalletTransaction


class LedgerEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = LedgerEntry
        fields = [
            "id",
            "member_id",
            "membership_id",
            "payment_id",
            "entry_type",
            "direction",
            "amount",
            "description",
            "created_at",
        ]


class PaymentTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentTransaction
        fields = [
            "id",
            "member_id",
            "membership_id",
            "amount",
            "refunded_amount",
            "method",
            "status",
            "idempotency_key",
            "note",
            "created_at",
        ]


class CreatePaymentSerializer(serializers.Serializer):
    member_id = serializers.UUIDField()
    membership_id = serializers.UUIDField(required=False, allow_null=True)
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    method = serializers.ChoiceField(choices=PaymentMethod.choices)
    note = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class RefundPaymentSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    reason = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ["id", "branch", "name", "category", "price", "stock_quantity", "is_active"]


class WalletTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = WalletTransaction
        fields = ["id", "tx_type", "amount", "description", "created_at"]


class WalletTopupSerializer(serializers.Serializer):
    member_id = serializers.UUIDField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    note = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class PosSaleSerializer(serializers.Serializer):
    member_id = serializers.UUIDField()
    product_id = serializers.UUIDField()
    quantity = serializers.IntegerField(min_value=1, default=1)
    payment_source = serializers.ChoiceField(choices=["wallet", "cash", "pos"], default="pos")
