from django.contrib import admin

from .models import Order, CartItem, SellerOrder, OrderItem


admin.site.register(Order)
admin.site.register(CartItem)
admin.site.register(SellerOrder)
admin.site.register(OrderItem)


