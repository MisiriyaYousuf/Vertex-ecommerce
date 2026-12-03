from decimal import ROUND_DOWN, Decimal

from django.db import transaction
from django.db.models import Sum
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone

from .models import (
    CancellationRequest,
    ReturnRequest,
    Wallet,
    WalletTransaction,
)

CENT = Decimal("0.01")


def get_wallet(user):
    wallet, _ = Wallet.objects.get_or_create(user=user)
    return wallet


def refund_amount_for_item(item, quantity=None):

    order = item.order
    items = sorted(order.items.all(), key=lambda row: row.pk)
    item_value = sum((row.item_total for row in items), Decimal("0.00"))
    if not item_value:
        return Decimal("0.00")
    paid_total = max(Decimal("0.00"), order.total_amount).quantize(CENT)
    shares = []
    for row in items:
        exact = paid_total * row.item_total / item_value
        rounded_down = exact.quantize(CENT, rounding=ROUND_DOWN)
        shares.append([row.pk, rounded_down, exact - rounded_down])
    cents_left = int(
        (paid_total - sum((share[1] for share in shares), Decimal("0.00"))) / CENT
    )
    for share in sorted(shares, key=lambda value: (-value[2], value[0]))[:cents_left]:
        share[1] += CENT
    amount = next(amount for item_id, amount, _remainder in shares if item_id == item.pk)
    if quantity is not None and item.quantity:
        amount = (amount * quantity / item.quantity).quantize(CENT)
    return amount


def mark_fully_refunded(order):
    if (
        order.payment_status == "Paid"
        and not order.items.exclude(status__in=["Cancelled", "Returned"]).exists()
    ):
        order.payment_status = "Refunded"
        order.save(update_fields=["payment_status", "updated_at"])


@transaction.atomic
def debit_wallet_for_order(user, order):
    wallet = Wallet.objects.select_for_update().get(user=user)
    amount = order.total_amount.quantize(CENT)
    if wallet.balance < amount:
        raise ValueError("Your wallet balance is not enough to pay for this order.")
    wallet.balance -= amount
    wallet.save(update_fields=["balance", "updated_at"])
    WalletTransaction.objects.create(
        wallet=wallet,
        transaction_type=WalletTransaction.PURCHASE,
        amount=amount,
        balance_after=wallet.balance,
        description=f"Wallet payment for order #{order.pk}",
        order=order,
    )


@transaction.atomic
def credit_item_refund(item, transaction_type, description):
    existing = WalletTransaction.objects.filter(
        order_item=item, transaction_type=transaction_type
    ).first()
    if existing:
        return existing
    wallet, _ = Wallet.objects.get_or_create(user=item.order.user)
    wallet = Wallet.objects.select_for_update().get(pk=wallet.pk)
    amount = refund_amount_for_item(item)
    if amount <= 0:
        return None
    wallet.balance += amount
    wallet.save(update_fields=["balance", "updated_at"])
    return WalletTransaction.objects.create(
        wallet=wallet,
        transaction_type=transaction_type,
        amount=amount,
        balance_after=wallet.balance,
        description=description,
        order=item.order,
        order_item=item,
    )


def restock_item(item):
    if item.variant_id:
        item.variant.quantity += item.quantity
        item.variant.save(update_fields=["quantity", "updated_at"])


@transaction.atomic
def approve_return_request(return_request_id, admin_user=None):
    request = (
        ReturnRequest.objects.select_for_update()
        .select_related(
            "order_item__order", "order_item__product", "order_item__variant"
        )
        .get(pk=return_request_id)
    )
    if request.status != ReturnRequest.PENDING:
        return False, "This return request has already been reviewed."
    item = request.order_item
    order = item.order
    if item.status != "Delivered":
        return False, "The order item is no longer eligible for return."
    request.status = ReturnRequest.APPROVED
    request.reviewed_by = admin_user
    request.approved_at = timezone.now()
    request.reviewed_at = timezone.now()
    request.return_instructions = request.return_instructions or (
        "Pack the item with all included accessories. Our team will arrange pickup; "
        "keep the item and order details ready for the courier."
    )
    request.save(update_fields=["status", "reviewed_by", "approved_at", "reviewed_at", "return_instructions", "updated_at"])
    _notify_return_customer(request, "Return approved", request.return_instructions)
    return True, f"Return request {request.return_id} approved."


@transaction.atomic
def reject_return_request(return_request_id, admin_user, note=""):
    request = ReturnRequest.objects.select_for_update().get(pk=return_request_id)
    if request.status != ReturnRequest.PENDING:
        return False, "This return request has already been reviewed."
    if not note.strip():
        return False, "A rejection reason is required."
    request.status = ReturnRequest.REJECTED
    request.reviewed_by = admin_user
    request.reviewed_at = timezone.now()
    request.admin_note = note
    request.save(update_fields=["status", "reviewed_by", "reviewed_at", "admin_note", "updated_at"])
    _notify_return_customer(request, "Return rejected", request.admin_note)
    return True, f"Return request {request.return_id} rejected."


def _notify_return_customer(return_request, subject, detail):
    user = return_request.user
    if not user.email:
        return
    transaction.on_commit(lambda: send_mail(
        subject=f"{subject} · {return_request.return_id}",
        message=f"Your return request for {return_request.order_item.product_name} is {subject.lower()}.\n\n{detail}",
        from_email=getattr(settings, "DEFAULT_FROM_EMAIL", None),
        recipient_list=[user.email],
        fail_silently=True,
    ))


@transaction.atomic
def update_return_status(return_request_id, status, admin_user=None, resellable=False):
    request = ReturnRequest.objects.select_for_update().select_related(
        "order_item__order", "order_item__variant"
    ).get(pk=return_request_id)
    allowed = {
        ReturnRequest.APPROVED: {ReturnRequest.PICKUP_SCHEDULED},
        ReturnRequest.PICKUP_SCHEDULED: {ReturnRequest.PRODUCT_RECEIVED},
        ReturnRequest.PRODUCT_RECEIVED: {ReturnRequest.REFUND_PROCESSING},
        ReturnRequest.REFUND_PROCESSING: {ReturnRequest.REFUNDED},
        ReturnRequest.REFUNDED: {ReturnRequest.COMPLETED},
    }
    if status not in allowed.get(request.status, set()):
        return False, "This return status cannot be changed to the selected step."
    item, order = request.order_item, request.order_item.order
    if status == ReturnRequest.PRODUCT_RECEIVED:
        request.resellable = bool(resellable)
        update_fields = []
        completed_statuses = [
            ReturnRequest.PRODUCT_RECEIVED,
            ReturnRequest.REFUND_PROCESSING,
            ReturnRequest.REFUNDED,
            ReturnRequest.COMPLETED,
        ]
        already_received = item.return_request.filter(
            status__in=completed_statuses
        ).aggregate(total=Sum("quantity"))["total"] or 0
        if already_received + request.quantity >= item.quantity:
            item.status = "Returned"
            update_fields.append("status")
        item.return_reason = request.get_reason_display()
        update_fields.append("return_reason")
        item.save(update_fields=update_fields)
        if request.resellable and item.variant_id:
            variant = type(item.variant).objects.select_for_update().get(pk=item.variant_id)
            variant.quantity += request.quantity
            variant.save(update_fields=["quantity", "updated_at"])
        from orders.views import update_status
        update_status(order)
    if status == ReturnRequest.REFUND_PROCESSING:
        if order.payment_status != "Paid":
            return False, "A refund is not due because the order payment was not captured."
        request.refund_amount = refund_amount_for_item(item, request.quantity)
    if status == ReturnRequest.REFUNDED:
        if order.payment_status != "Paid":
            return False, "A refund is not due because the order payment was not captured."
        existing = WalletTransaction.objects.filter(
            return_request=request, transaction_type=WalletTransaction.RETURN_REFUND
        ).exists()
        if existing:
            return False, "A refund has already been credited for this order item."
        wallet, _ = Wallet.objects.get_or_create(user=order.user)
        wallet = Wallet.objects.select_for_update().get(pk=wallet.pk)
        amount = request.refund_amount or refund_amount_for_item(item, request.quantity)
        wallet.balance += amount
        wallet.save(update_fields=["balance", "updated_at"])
        WalletTransaction.objects.create(
            wallet=wallet, transaction_type=WalletTransaction.RETURN_REFUND,
            amount=amount, balance_after=wallet.balance,
            description=f"Return refund for order #{order.pk}", order=order, order_item=item,
            return_request=request,
        )
        request.refund_amount = amount
        mark_fully_refunded(order)
        _notify_return_customer(request, "Refund credited", f"₹{amount:.2f} has been credited to your wallet.")
    request.status = status
    request.reviewed_by = admin_user
    request.save(update_fields=["status", "reviewed_by", "refund_amount", "resellable", "updated_at"])
    return True, f"Return request {request.return_id} updated to {request.get_status_display()}."


@transaction.atomic
def approve_cancellation_request(cancellation_request_id, admin_user=None):
    request = (
        CancellationRequest.objects.select_for_update()
        .select_related(
            "order_item__order",
            "order_item__product",
            "order_item__variant",
        )
        .get(pk=cancellation_request_id)
    )
    if request.status != CancellationRequest.PENDING:
        return False, "This cancellation request has already been reviewed."

    item = request.order_item
    order = item.order
    if item.status == "Delivered":
        request.status = CancellationRequest.REJECTED
        request.reviewed_by = admin_user
        request.reviewed_at = timezone.now()
        request.review_note = "A delivered item cannot be cancelled or refunded."
        request.save(
            update_fields=["status", "reviewed_by", "reviewed_at", "review_note"]
        )
        return False, "Cancellation rejected: delivered items cannot be refunded."

    if item.status in ["Cancelled", "Returned"]:
        return False, "This order item has already reached a final status."

    item.status = "Cancelled"
    item.cancellation_reason = request.reason
    item.save(update_fields=["status", "cancellation_reason"])
    restock_item(item)

    from orders.views import update_status

    update_status(order)
    if order.payment_status == "Paid":
        credit_item_refund(
            item,
            WalletTransaction.CANCEL_REFUND,
            f"Approved cancellation refund for order #{order.pk}",
        )
        mark_fully_refunded(order)

    request.status = CancellationRequest.APPROVED
    request.reviewed_by = admin_user
    request.reviewed_at = timezone.now()
    request.save(update_fields=["status", "reviewed_by", "reviewed_at"])
    if order.payment_status == "Paid":
        return (
            True,
            f"Cancellation for order #{order.pk} approved and refunded to wallet.",
        )
    return (
        True,
        f"Cancellation for order #{order.pk} approved. No payment refund was due.",
    )


@transaction.atomic
def reject_cancellation_request(cancellation_request_id, admin_user, note=""):
    request = CancellationRequest.objects.select_for_update().get(
        pk=cancellation_request_id
    )
    if request.status != CancellationRequest.PENDING:
        return False, "This cancellation request has already been reviewed."

    request.status = CancellationRequest.REJECTED
    request.reviewed_by = admin_user
    request.reviewed_at = timezone.now()
    request.review_note = note
    request.save(update_fields=["status", "reviewed_by", "reviewed_at", "review_note"])
    return (
        True,
        f"Cancellation request for order item #{request.order_item_id} rejected.",
    )
