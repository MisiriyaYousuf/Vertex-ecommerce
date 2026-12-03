from django.urls import path

from . import views

app_name = "orders"

urlpatterns = [
    path("checkout/", views.checkout, name="checkout"),
    path("coupon/apply/", views.apply_coupon, name="apply_coupon"),
    path("coupon/remove/", views.remove_coupon, name="remove_coupon"),
    path("order-detail/<int:order_id>/", views.order_detail, name="order_detail_by_id"),
    path("order-detail/", views.order_detail, name="order_detail"),
    path("place-order/", views.place_order, name="place_order"),
    path("razorpay-payment/", views.razorpay_payment, name="razorpay_payment"),
    path("razorpay-create/", views.razorpay_create, name="razorpay_create"),
    path("razorpay-verify/", views.razorpay_verify, name="razorpay_verify"),
    path("order-success/", views.order_success, name="order_success"),
    path("order-failure/", views.order_failure, name="order_failure"),
    path(
        "download-invoice/",
        views.download_invoice,
        name="download_invoice",
    ),
    path("orders/", views.order_list, name="order_list"),
    path("view-order/<int:order_id>/", views.view_order, name="view_order_detail"),
    path("view-order/", views.view_order, name="view_order"),
    path("cancel-order/", views.cancel_order, name="cancel_order"),
    path(
        "cancellation-success/", views.cancellation_success, name="cancellation_success"
    ),
    path("return-order/", views.return_order, name="return_order"),
    path("return-success/", views.return_success, name="return_success"),
    path("returns/", views.my_returns, name="my_returns"),
    path("returns/<str:return_id>/", views.return_details, name="return_details"),
]
