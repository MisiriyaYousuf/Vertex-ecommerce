from django.urls import path

from . import views

app_name = "customadmin"
urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("logout/", views.logout_view, name="logout"),
    path("users/", views.user_management, name="user_management"),
    path("users/block/", views.block_user, name="block_user"),
    path("users/unblock/", views.unblock_user, name="unblock_user"),
    path("categories/", views.category_management, name="category_management"),
    path("categories/add/", views.add_category, name="add_category"),
    path("categories/edit/", views.edit_category, name="edit_category"),
    path("categories/delete/", views.delete_category, name="delete_category"),
    path("products/add/", views.add_product, name="add_product"),
    path("products/", views.list_product, name="list_product"),
    path("products/<int:product_id>/", views.view_product, name="view_product"),
    path("products/edit/", views.edit_product, name="edit_product"),
    path("products/delete/", views.delete_product, name="delete_product"),
    path(
        "products/delete-image/",
        views.delete_product_image,
        name="delete_product_image",
    ),
    path(
        "products/delete-variant-image/",
        views.delete_variant_image,
        name="delete_variant_image",
    ),
    path("orders/", views.order_management, name="order_management"),
    path("orders/detail/", views.admin_order_detail, name="admin_order_detail"),
    path(
        "orders/update-status/", views.update_order_status, name="update_order_status"
    ),
    path(
        "orders/refund-requests/",
        views.refund_request_management,
        name="refund_request_management",
    ),
    path(
        "orders/refund-requests/review/",
        views.review_refund_request,
        name="review_refund_request",
    ),
    path("orders/returns/<str:return_id>/", views.admin_return_detail, name="admin_return_detail"),
    path("orders/returns/<str:return_id>/update/", views.admin_update_return, name="admin_update_return"),
    path("coupons/", views.coupon_management, name="coupon_management"),
    path("coupons/list/", views.coupon_list, name="coupon_list"),
    path("coupons/view/", views.view_coupon, name="view_coupon"),
    path("coupons/edit/", views.edit_coupon, name="edit_coupon"),
    path("coupons/delete/", views.delete_coupon, name="delete_coupon"),
    path("offers/", views.offer_management, name="offer_management"),
    path("offers/list/", views.offer_list, name="offer_list"),
    path(
        "offers/<str:offer_type>/<int:offer_id>/edit/",
        views.edit_offer,
        name="edit_offer",
    ),
    path(
        "offers/<str:offer_type>/<int:offer_id>/toggle/",
        views.toggle_offer,
        name="toggle_offer",
    ),
    path(
        "offers/<str:offer_type>/<int:offer_id>/delete/",
        views.delete_offer,
        name="delete_offer",
    ),
    path("inventory/", views.inventory_management, name="inventory_management"),
    path(
        "wallet/",
        views.wallet_management,
        name="wallet_management",
    ),
    path(
        "wallet/transactions/<int:transaction_id>/",
        views.wallet_transaction_detail,
        name="wallet_transaction_detail",
    ),
]
