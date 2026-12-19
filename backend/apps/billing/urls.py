from django.urls import path
from .views import (
    MemberLedgerView,
    PaymentCreateView,
    PaymentGatewayWebhookView,
    PaymentRefundView,
)

urlpatterns = [
    path("members/<uuid:member_id>/ledger/", MemberLedgerView.as_view(), name="member-ledger"),
    path("payments/", PaymentCreateView.as_view(), name="payment-create"),
    path("payments/<uuid:payment_id>/refund/", PaymentRefundView.as_view(), name="payment-refund"),
    path(
        "webhooks/payment-gateway/",
        PaymentGatewayWebhookView.as_view(),
        name="payment-gateway-webhook",
    ),
]
