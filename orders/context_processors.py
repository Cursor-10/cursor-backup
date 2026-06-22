from .models import SessionCart, Order, OrderStatus


def cart_count(request):

    count = 0

    if request.user.is_authenticated and request.user.is_customer:

        order = Order.objects.filter(
            customer=request.user.customer,
            status=OrderStatus.DRAFT
        ).first()

        if order:
            count = order.total_items

    else:
        cart = SessionCart(request.session)
        count = cart.total_items

    return {
        "cart_count": count
    }