from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.db.models import Q


class Wallet(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="wallet",
    )
    balance = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Wallet for {self.user} (₹{self.balance})"


class WalletTransaction(models.Model):
    CREDIT = "CREDIT"
    DEBIT = "DEBIT"
    CANCEL_REFUND = "CANCEL_REFUND"
    RETURN_REFUND = "RETURN_REFUND"
    PURCHASE = "PURCHASE"
    TYPE_CHOICES = [
        (CREDIT, "Credit"),
        (DEBIT, "Debit"),
        (CANCEL_REFUND, "Cancellation refund"),
        (RETURN_REFUND, "Return refund"),
        (PURCHASE, "Wallet purchase"),
    ]

    wallet = models.ForeignKey(
        Wallet, on_delete=models.CASCADE, related_name="transactions"
    )
    transaction_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    balance_after = models.DecimalField(max_digits=12, decimal_places=2)
    description = models.CharField(max_length=255)
    order = models.ForeignKey(
        "orders.Order",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="wallet_transactions",
    )
    order_item = models.ForeignKey(
        "orders.OrderItem",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="wallet_transactions",
    )
    return_request = models.ForeignKey(
        "wallet.ReturnRequest",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="wallet_transactions",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["order", "transaction_type"],
                condition=Q(order__isnull=False, transaction_type="PURCHASE"),
                name="wallet_unique_purchase_per_order",
            ),
            models.UniqueConstraint(
                fields=["order_item", "transaction_type"],
                condition=Q(
                    order_item__isnull=False,
                    transaction_type="CANCEL_REFUND",
                ),
                name="wallet_unique_cancellation_refund_per_item",
            ),
            models.UniqueConstraint(
                fields=["return_request", "transaction_type"],
                condition=Q(return_request__isnull=False, transaction_type="RETURN_REFUND"),
                name="wallet_unique_return_refund_per_request",
            ),
        ]

    def __str__(self):
        return f"{self.get_transaction_type_display()} ₹{self.amount}"


class ReturnRequest(models.Model):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    PICKUP_SCHEDULED = "PICKUP_SCHEDULED"
    PRODUCT_RECEIVED = "PRODUCT_RECEIVED"
    REFUND_PROCESSING = "REFUND_PROCESSING"
    REFUNDED = "REFUNDED"
    COMPLETED = "COMPLETED"
    STATUS_CHOICES = [
        (PENDING, "Pending"),
        (APPROVED, "Approved"),
        (REJECTED, "Rejected"),
        (PICKUP_SCHEDULED, "Pickup Scheduled"),
        (PRODUCT_RECEIVED, "Product Received"),
        (REFUND_PROCESSING, "Refund Processing"),
        (REFUNDED, "Refunded"),
        (COMPLETED, "Completed"),
    ]

    REASON_CHOICES = [
        ("DEFECTIVE", "Defective Product"),
        ("DAMAGED", "Damaged Product"),
        ("WRONG_ITEM", "Wrong Product"),
        ("SIZE_ISSUE", "Size Issue"),
        ("NOT_AS_DESCRIBED", "Not as Described"),
        ("OTHER", "Other"),
    ]

    return_id = models.CharField(max_length=20, unique=True, null=True, blank=True)
    order = models.ForeignKey(
        "orders.Order", on_delete=models.PROTECT, related_name="return_requests"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="return_requests"
    )

    order_item = models.ForeignKey(
        "orders.OrderItem",
        on_delete=models.PROTECT,
        related_name="return_request",
    )
    reason = models.CharField(max_length=30, choices=REASON_CHOICES)
    description = models.TextField(blank=True)
    quantity = models.PositiveIntegerField(default=1)
    refund_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    return_instructions = models.TextField(blank=True)
    resellable = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=PENDING)
    requested_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="reviewed_return_requests",
    )
    admin_note = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-requested_at"]

    def __str__(self):
        return f"{self.return_id or 'Return'} for order #{self.order_id} ({self.status})"

    @staticmethod
    def eligibility_deadline(order_item):
        delivered_on = (
            order_item.delivered_at.date()
            if order_item.delivered_at
            else order_item.order.updated_at.date()
        )
        return delivered_on + timedelta(days=10)

    @classmethod
    def is_item_return_eligible(cls, order_item, today=None):
        today = today or timezone.localdate()
        return (
            order_item.status == "Delivered"
            and today <= cls.eligibility_deadline(order_item)
        )

    def save(self, *args, **kwargs):
        if self.pk is None:
            super().save(*args, **kwargs)
            if not self.return_id:
                self.return_id = f"RET{self.pk:03d}"
                type(self).objects.filter(pk=self.pk).update(return_id=self.return_id)
            return
        super().save(*args, **kwargs)


class CancellationRequest(models.Model):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    STATUS_CHOICES = [
        (PENDING, "Pending review"),
        (APPROVED, "Approved"),
        (REJECTED, "Rejected"),
    ]

    order_item = models.OneToOneField(
        "orders.OrderItem",
        on_delete=models.CASCADE,
        related_name="cancellation_request",
    )
    reason = models.TextField()
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default=PENDING,
    )
    requested_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="reviewed_cancellation_requests",
    )
    review_note = models.TextField(blank=True)

    class Meta:
        ordering = ["-requested_at"]

    def __str__(self):
        return f"Cancellation for order item #{self.order_item_id} ({self.status})"
