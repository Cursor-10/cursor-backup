from django.urls import path

from . import views

app_name = "orders"

urlpatterns = [
    path("cart/",views.cart_detail,name="cart_detail",),
    path("cart/add/<int:product_id>/",views.add_to_cart,name="add_to_cart",),
    path("cart/increase/<int:product_id>/",views.increase_cart_item_quantity,name="increase_cart_item_quantity",),
    path("cart/decrease/<int:product_id>/",views.decrease_cart_item_quantity,name="decrease_cart_item_quantity",),
    path("cart/remove/<int:product_id>/",views.remove_cart_item,name="remove_cart_item",),
    path("checkout/",views.checkout,name="checkout",),
    path("customer/orders/",views.customer_orders,name="customer_orders",),
    path("customer/orders/<int:order_id>/",views.customer_order_detail,name="customer_order_detail",),
    path("customer/orders/<int:order_id>/cancel/",views.cancel_order,name="cancel_order",),
    path("seller/orders/",views.seller_orders_all,name="seller_orders",),
    path("seller/orders/active/",views.seller_orders_active,name="seller_orders_active",),
    path("seller/orders/history/",views.seller_order_history,name="seller_order_history",),
    path("seller/orders/<int:order_id>/accept/",views.seller_accept_order,name="seller_accept_order",),
    path("seller/orders/<int:order_id>/process/",views.seller_process_order,name="seller_process_order",),
    path("seller/orders/<int:order_id>/complete/",views.seller_complete_order,name="seller_complete_order",),
    path("seller/orders/<int:order_id>/cancel/",views.seller_cancel_order,name="seller_cancel_order",),
    path("seller/orders/<int:order_id>/",views.seller_order_detail,name="seller_order_detail",),
path(
    "customer/orders/history/",
    views.customer_order_history,
    name="customer_order_history",
),
]