from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import render

from orders.models import Order

from .services import get_wallet


@login_required
def wallet_home(request):
    wallet = get_wallet(request.user)
    transactions = Paginator(
        wallet.transactions.select_related("order", "order_item"), 20
    ).get_page(request.GET.get("page"))

    order_numbers = {}
    for entry in transactions:
        if entry.order_id and entry.order_id not in order_numbers:
            order_numbers[entry.order_id] = Order.objects.filter(
                user=request.user,
                id__lte=entry.order_id,
            ).count()

        entry.customer_order_number = order_numbers.get(entry.order_id)
        entry.display_description = entry.description
        if entry.order_id and entry.display_description:
            entry.display_description = entry.display_description.replace(
                f"#{entry.order_id}",
                f"#{entry.customer_order_number}",
            )

    return render(
        request,
        "wallet_home.html",
        {
            "wallet": wallet,
            "transactions": transactions,
        },
    )
