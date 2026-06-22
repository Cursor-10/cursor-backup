import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.db.models import Sum
from django.db.models import Avg
from interactions.models import SellerReviewCustomer
from decimal import Decimal

from django.core.exceptions import ValidationError
from products.models import Product
from .models import Order, OrderStatus, SellerOrder, SellerOrderStatus, SessionCart
from django.http import JsonResponse

def get_cart(request):

    if request.user.is_authenticated and request.user.is_customer:
        return Order.get_or_create_draft(request.user.customer)

    if not request.session.session_key:
        request.session.create()

    return SessionCart(request.session)



def add_to_cart(request, product_id):

    if request.method != "POST":
        return JsonResponse(
            {"success": False},
            status=403
        )

    product = get_object_or_404(Product, pk=product_id)

    cart = get_cart(request)

    try:
        data = json.loads(request.body)
        quantity = int(data.get("quantity", 1))

        cart.add_item(
            product,
            quantity=quantity,
        )

        return JsonResponse({
            "success": True
        })

    except ValidationError as e:
        return JsonResponse({
            "success": False,
            "message": e.messages[0]
        })

    except Exception:
        return JsonResponse({
            "success": False,
            "message": "Invalid request."
        })

def cart_detail(request):

    # ==========================
    # Customer Cart
    # ==========================
    if request.user.is_authenticated and request.user.is_customer:

        cart = Order.get_or_create_draft(
            request.user.customer
        )

        seller_groups = []

        for seller, items in cart.grouped_by_seller.items():

            seller_subtotal = sum(
                item.total_price for item in items
            ) or Decimal("0.00")

            delivery_free = seller.delivery_free or Decimal("0.00")

            seller_groups.append({
                "seller": seller,
                "items": items,
                "subtotal": seller_subtotal,
                "delivery_free": delivery_free,
                "total": seller_subtotal + delivery_free,
            })

        context = {
            "cart": cart,
            "items": cart.items,
            "seller_groups": seller_groups,
            "subtotal": cart.subtotal,
            "delivery_total": cart.total_delivery_free,
            "grand_total": cart.grand_total,
            "total_items": cart.total_items,
        }

    # ==========================
    # Guest Cart
    # ==========================
    else:

        cart = SessionCart(request.session)

        seller_dict = {}

        for item in cart.items:

            seller = item.product.seller

            if seller not in seller_dict:
                seller_dict[seller] = []

            seller_dict[seller].append(item)

        seller_groups = []

        for seller, items in seller_dict.items():

            seller_subtotal = sum(
                item.total_price for item in items
            ) or Decimal("0.00")

            delivery_free = seller.delivery_free or Decimal("0.00")

            seller_groups.append({
                "seller": seller,
                "items": items,
                "subtotal": seller_subtotal,
                "delivery_free": delivery_free,
                "total": seller_subtotal + delivery_free,
            })

        context = {
            "cart": cart,
            "items": cart.items,
            "seller_groups": seller_groups,
            "subtotal": cart.subtotal,
            "grand_total": cart.grand_total,
            "total_items": cart.total_items,
        }

    return render(
        request,
        "customer/cart_details.html",
        context,
    )


def increase_cart_item_quantity(request, product_id):

    if request.method != "POST":
        return redirect("accounts:forbidden_error")
    product = get_object_or_404(
        Product,
        pk=product_id,
    )

    cart = get_cart(request)

    try:
        cart.increase_quantity(
            product,
            quantity=1,
        )

        messages.success(request, "Quantity updated successfully.")

    except ValidationError as e:

        messages.error(
            request,
            e.messages[0],
        )

    return redirect("orders:cart_detail")


def decrease_cart_item_quantity(request, product_id):

    if request.method != "POST":
        return redirect("accounts:forbidden_error")
    product = get_object_or_404(
        Product,
        pk=product_id,
    )

    cart = get_cart(request)

    try:

        cart.decrease_quantity(
            product,
            quantity=1,
        )

        messages.success(
            request,
            "Quantity updated successfully.",
        )

    except ValidationError as e:

        messages.error(
            request,
            e.messages[0],
        )

    return redirect("orders:cart_detail")


def remove_cart_item(request, product_id):

    if request.method != "POST":
        return redirect("accounts:forbidden_error")
    product = get_object_or_404(
        Product,
        pk=product_id,
    )

    cart = get_cart(request)

    try:

        cart.remove_item(product)

        messages.success(
            request,
            "Item removed successfully.",
        )

    except ValidationError as e:

        messages.error(
            request,
            e.messages[0],
        )

    return redirect("orders:cart_detail")


@login_required(login_url="accounts:authorization_error")
def customer_orders(request):

    if not request.user.is_customer:
        return redirect("accounts:forbidden_error")

    orders = (
        Order.objects.filter(customer=request.user.customer)
        .exclude(status=OrderStatus.DRAFT)
        .prefetch_related(
            "seller_orders__seller",
            "seller_orders__items__product",
        )
        .order_by("-created_at")
    )

    # الفلترة حسب الحالة
    status = request.GET.get("status")

    if status:
        orders = orders.filter(status=status)

    context = {
        "orders": orders,

        # الإحصائيات تبقى على جميع الطلبات
        "total_orders": Order.objects.filter(
            customer=request.user.customer
        ).exclude(status=OrderStatus.DRAFT).count(),

        "pending_orders": Order.objects.filter(
            customer=request.user.customer,
            status="pending"
        ).count(),

        "completed_orders": Order.objects.filter(
            customer=request.user.customer,
            status="completed"
        ).count(),

        "cancelled_orders": Order.objects.filter(
            customer=request.user.customer,
            status="cancelled"
        ).count(),

        "current_status": status,
    }

    return render(
        request,
        "customer/orders.html",
        context,
    )


@login_required(login_url="accounts:authorization_error")
def customer_order_detail(request, order_id):

    if not request.user.is_customer:
        return redirect("accounts:forbidden_error")

    order = get_object_or_404(
        Order.objects.exclude(
            status=OrderStatus.DRAFT,
        ).prefetch_related(
            "seller_orders__seller",
            "seller_orders__items__product__images",
        ),
        id=order_id,
        customer=request.user.customer,
    )

    return render(
        request,
        "customer/order_details.html",
        {
            "order": order,
            
        },
    )


@login_required(login_url="accounts:authorization_error")
def cancel_order(request, order_id):

    if not request.user.is_customer:
        return redirect("accounts:forbidden_error")

    if request.method != "POST":
        return redirect("accounts:forbidden_error")

    order = get_object_or_404(
        Order.objects.exclude(
            status=OrderStatus.DRAFT,
        ),
        id=order_id,
        customer=request.user.customer,
    )

    try:

        order.cancel()

        messages.success(
            request,
            "Order cancelled successfully.",
        )

    except ValidationError as e:

        messages.error(
            request,
            e.messages[0],
        )

    return redirect(
        "orders:customer_order_detail",
        order_id=order.id,
    )


@login_required(login_url="accounts:forbidden_error")
def seller_orders_all(request):

    if not request.user.is_seller:
        return redirect("accounts:forbidden_error")

    orders = (
        SellerOrder.objects.filter(seller=request.user.seller)
        .select_related(
            "order",
            "order__customer",
            "order__customer__user",
        )
        .prefetch_related("items")
        .order_by("-created_at")
    )
    context = {
            "seller_orders": orders,

            "total_orders": orders.count(),

            "pending_orders":
                orders.filter(
                    status=SellerOrderStatus.PENDING
                ).count(),

            "processing_orders":
                orders.filter(
                    status=SellerOrderStatus.PROCESSING
                ).count(),

            "completed_orders":
                orders.filter(
                    status=SellerOrderStatus.COMPLETED
                ).count(),
        }

    return render(
        request,
        "seller/order_list.html",
        context,
    )


@login_required(login_url="accounts:authorization_error")
def seller_orders_active(request):

    if not request.user.is_seller:
        return redirect("accounts:forbidden_error")

    orders = (
        SellerOrder.objects.filter(
            seller=request.user.seller,
            status__in=[
                SellerOrderStatus.PENDING,
                SellerOrderStatus.ACCEPTED,
                SellerOrderStatus.PROCESSING,
            ],
        )
        .select_related(
            "order",
            "order__customer",
            "order__customer__user",
        )
        .order_by("-created_at")
    )

    return render(
        request,
        "orders/seller/active_orders.html",
        {
            "seller_orders": orders,
        },
    )


@login_required(login_url="accounts:authorization_error")
def seller_order_history(request):

    if not request.user.is_seller:
        return redirect("accounts:forbidden_error")

    orders = (
        SellerOrder.objects.filter(
            seller=request.user.seller,
            status__in=[
                SellerOrderStatus.COMPLETED,
                SellerOrderStatus.CANCELLED,
            ],
        )
        .select_related(
            "order",
            "order__customer",
            "order__customer__user",
        )
        .prefetch_related(
            "items__product",
        )
        .order_by("-updated_at")
    )
    for order in orders:

        avg_rating = (
            SellerReviewCustomer.objects.filter(
                customer=order.order.customer
            ).aggregate(avg=Avg("rating"))["avg"]
        )

        order.customer_rating = avg_rating
    completed_count = orders.filter(
        status=SellerOrderStatus.COMPLETED
    ).count()

    cancelled_count = orders.filter(
        status=SellerOrderStatus.CANCELLED
    ).count()

    completed_orders = orders.filter(
        status=SellerOrderStatus.COMPLETED
    )

    total_revenue = sum(
        order.total_price for order in completed_orders
    ) or 0

    context = {
        "seller_orders": orders,
        "completed_count": completed_count,
        "cancelled_count": cancelled_count,
        "total_revenue": total_revenue,
    }

    return render(
        request,
        "seller/seller_order_history.html",
        context,
    )


@login_required(login_url="accounts:authorization_error")
def seller_accept_order(request, order_id):

    if not request.user.is_seller:
        return redirect("accounts:forbidden_error")

    if request.method != "POST":
        return redirect("accounts:forbidden_error")

    seller_order = get_object_or_404(
        SellerOrder,
        id=order_id,
        seller=request.user.seller,
    )

    try:

        seller_order.accept()

        messages.success(
            request,
            "Order accepted successfully.",
        )

    except ValidationError as e:

        messages.error(
            request,
            e.messages[0],
        )

    return redirect("orders:seller_orders")


@login_required(login_url="accounts:authorization_error")
def seller_process_order(request, order_id):

    if not request.user.is_seller:
        return redirect("accounts:forbidden_error")

    if request.method != "POST":
        return redirect("accounts:forbidden_error")

    seller_order = get_object_or_404(
        SellerOrder,
        id=order_id,
        seller=request.user.seller,
    )

    try:

        seller_order.process()

        messages.success(
            request,
            "Order is now being processed.",
        )

    except ValidationError as e:

        messages.error(
            request,
            e.messages[0],
        )

    return redirect("orders:seller_orders")


@login_required(login_url="accounts:authorization_error")
def seller_complete_order(request, order_id):

    if not request.user.is_seller:
        return redirect("accounts:forbidden_error")

    if request.method != "POST":
        return redirect("accounts:forbidden_error")

    seller_order = get_object_or_404(
        SellerOrder,
        id=order_id,
        seller=request.user.seller,
    )

    try:

        seller_order.complete()

        messages.success(
            request,
            "Order marked as completed successfully.",
        )

    except ValidationError as e:

        messages.error(
            request,
            e.messages[0],
        )

    return redirect("orders:seller_orders")


@login_required(login_url="accounts:authorization_error")
def seller_cancel_order(request, order_id):

    if not request.user.is_seller:
        return redirect("accounts:forbidden_error")

    if request.method != "POST":
        return redirect("accounts:forbidden_error")

    seller_order = get_object_or_404(
        SellerOrder,
        id=order_id,
        seller=request.user.seller,
    )

    try:

        seller_order.cancel()

        messages.success(
            request,
            "Order cancelled successfully.",
        )

    except ValidationError as e:

        messages.error(
            request,
            e.messages[0],
        )

    return redirect("orders:seller_orders")



# @login_required(login_url="accounts:authorization_error")
# def checkout(request):

#     if not request.user.is_customer:
#         return redirect("accounts:forbidden_error")
#     if request.method == "POST":
#         messages.success(request, "Button works successfully!")
#         return redirect("orders:checkout")

#     cart = Order.get_or_create_draft(request.user.customer)

#     seller_groups = []

#     for seller, items in cart.grouped_by_seller.items():

#         seller_subtotal = sum(
#             item.total_price for item in items
#         ) or Decimal("0.00")

#         delivery_free = seller.delivery_free or Decimal("0.00")

#         seller_groups.append({
#             "seller": seller,
#             "items": items,
#             "subtotal": seller_subtotal,
#             "delivery_free": delivery_free,
#             "total": seller_subtotal + delivery_free,
#         })

#     context = {
#         "cart": cart,
#         "seller_groups": seller_groups,
#         "subtotal": cart.subtotal,
#         "delivery_total": cart.total_delivery_free,
#         "grand_total": cart.grand_total,
#     }

#     return render(
#         request,
#         "customer/checkout.html",
#         context,
#     )
@login_required(login_url="accounts:authorization_error")
def checkout(request):

    if not request.user.is_customer:
        return redirect("accounts:forbidden_error")

    cart = Order.get_or_create_draft(request.user.customer)

    if request.method == "POST":

        try:
            cart.checkout()

            messages.success(
                request,
                "Order placed successfully."
            )

            return redirect("orders:customer_orders")

        except ValidationError as e:
            messages.error(request, str(e))


    seller_groups = []

    for seller, items in cart.grouped_by_seller.items():

        seller_subtotal = sum(
            item.total_price for item in items
        ) or Decimal("0.00")

        delivery_free = seller.delivery_free or Decimal("0.00")

        seller_groups.append({
            "seller": seller,
            "items": items,
            "subtotal": seller_subtotal,
            "delivery_free": delivery_free,
            "total": seller_subtotal + delivery_free,
        })

    context = {
        "cart": cart,
        "seller_groups": seller_groups,
        "subtotal": cart.subtotal,
        "delivery_total": cart.total_delivery_free,
        "grand_total": cart.grand_total,
    }

    return render(
        request,
        "customer/checkout.html",
        context,
    )

def merge_session_cart(request):

    if "cart" not in request.session:
        return

    session_cart = SessionCart(request.session)

    order = Order.get_or_create_draft(request.user.customer)

    order.merge_session_cart(session_cart)    


@login_required(login_url="accounts:authorization_error")
def seller_order_detail(request, order_id):

    if not request.user.is_seller:
        return redirect("accounts:forbidden_error")

    seller_order = get_object_or_404(
        SellerOrder.objects.select_related(
            "order",
            "order__customer",
            "order__customer__user",
        ).prefetch_related(
            "items__product",
        ),
        id=order_id,
        seller=request.user.seller,
    )

    return render(
        request,
        "seller/seller_order_detail.html",
        {
            "seller_order": seller_order,
        },
    )






@login_required(login_url="accounts:authorization_error")
def customer_order_history(request):

    if not request.user.is_customer:
        return redirect("accounts:forbidden_error")

    orders = (
        Order.objects.filter(
            customer=request.user.customer,
            status__in=[
                OrderStatus.COMPLETED,
                OrderStatus.CANCELLED,
                OrderStatus.PARTIALLY_COMPLETED,
            ],
        )
        .prefetch_related(
            "seller_orders",
            "seller_orders__items",
        )
        .order_by("-updated_at")
    )

    completed_count = orders.filter(
        status=OrderStatus.COMPLETED
    ).count()

    cancelled_count = orders.filter(
        status=OrderStatus.CANCELLED
    ).count()

    context = {
        "orders": orders,
        "completed_count": completed_count,
        "cancelled_count": cancelled_count,
    }

    return render(
        request,
        "customer/orders_history.html",
        context,
    )





