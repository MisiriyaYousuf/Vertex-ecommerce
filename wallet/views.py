from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import render

from orders.models import Order

from .services import get_wallet


@login_required
def wallet_home(request):
    wallet = get_wallet(request.user)
    transactions = Paginator(
        wallet.transactions.select_related("order", "order_item"), 4
    ).get_page(request.GET.get("page"))

    entries = list(transactions.object_list)
    linked_order_ids = {entry.order_id for entry in entries if entry.order_id}
    order_number_by_id = {}

    if linked_order_ids:
        user_order_ids = Order.objects.filter(
            user=request.user,
            id__lte=max(linked_order_ids),
        ).order_by("id").values_list("id", flat=True)

        for user_order_number, order_id in enumerate(user_order_ids, start=1):
            if order_id in linked_order_ids:
                order_number_by_id[order_id] = user_order_number

    for entry in entries:
        entry.user_order_number = order_number_by_id.get(entry.order_id)

    return render(
        request,
        "wallet_home.html",
        {
            "wallet": wallet,
            "transactions": transactions,
        },
    )
