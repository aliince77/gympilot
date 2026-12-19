from django.urls import path
from .views import (
    BillingBalanceReportView,
    BillingReportExportView,
    MemberLedgerView,
    MemberWalletView,
    MyLedgerView,
    PaymentCreateView,
    PaymentGatewayWebhookView,
    PaymentRefundView,
    PosSaleView,
    ProductListCreateView,
    WalletTopupView,
)

urlpatterns = [
    path("my-ledger/", MyLedgerView.as_view(), name="my-ledger"),
    path("members/<uuid:member_id>/ledger/", MemberLedgerView.as_view(), name="member-ledger"),
    path("members/<uuid:member_id>/wallet/", MemberWalletView.as_view(), name="member-wallet"),
    path("reports/balances/", BillingBalanceReportView.as_view(), name="billing-balance-report"),
    path("reports/export/", BillingReportExportView.as_view(), name="billing-report-export"),
    path("payments/", PaymentCreateView.as_view(), name="payment-create"),
    path("payments/<uuid:payment_id>/refund/", PaymentRefundView.as_view(), name="payment-refund"),
    path("products/", ProductListCreateView.as_view(), name="product-list-create"),
    path("wallet/topup/", WalletTopupView.as_view(), name="wallet-topup"),
    path("pos/sell/", PosSaleView.as_view(), name="pos-sell"),
    path(
        "webhooks/payment-gateway/",
        PaymentGatewayWebhookView.as_view(),
        name="payment-gateway-webhook",
    ),
]
