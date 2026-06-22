from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.db.models import F, Sum, DecimalField
from django.core.validators import MinValueValidator
from accounts.models import Customer
from collections import defaultdict
from dataclasses import dataclass
from products.models import Product
from .constants import SellerOrderStatus



class PaymentMethod(models.TextChoices):
    CASH_ON_DELIVERY = "cash_on_delivery", "Cash on Delivery"


class PaymentStatus(models.TextChoices):
    UNPAID = "unpaid", "unpaid"
    PAID = "paid", "Paid"




class OrderStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    PENDING = "pending", "Pending"
    COMPLETED = "completed", "Completed"
    CANCELLED = "cancelled", "Cancelled"
    PARTIALLY_COMPLETED = "partially_completed", "Partially Completed"


# ============================
# session
# ============================
@dataclass
class SessionCartItem:
    product: Product
    quantity: int
    unit_price: Decimal

    @property
    def total_price(self):
        return self.quantity * self.unit_price


class SessionCart:

    def __init__(self, session):

        self.session = session

        self.cart = session.setdefault(
            "cart",
            {},
        )

    def add_item(
        self,
        product,
        quantity=1,
    ):

        current_quantity = self.cart.get(
            str(product.pk),
            0,
        )

        if quantity < 1:
            raise ValidationError("Quantity must be greater than zero.")
        new_quantity = current_quantity + quantity

        if new_quantity > product.quantity:

            raise ValidationError(f"Only {product.quantity} items available.")

        self.cart[str(product.pk)] = new_quantity

        self.session.modified = True

    @property
    def items(self):

        product_ids = self.cart.keys()

        products = Product.objects.filter(id__in=product_ids)

        existing_ids = {str(product.id) for product in products}

        removed = False

        for product_id in list(self.cart.keys()):

            if product_id not in existing_ids:

                del self.cart[product_id]
                removed = True

        if removed:
            self.session.modified = True
        items = []

        for product in products:

            quantity = self.cart.get(
                str(product.id),
                0,
            )

            items.append(
                SessionCartItem(
                    product=product,
                    quantity=quantity,
                    unit_price=product.price,
                )
            )

        return items

    @property
    def total_items(self):

        return sum(item.quantity for item in self.items)

    @property
    def subtotal(self):

        return sum(item.total_price for item in self.items) or Decimal("0.00")

    @property
    def grand_total(self):

        return self.subtotal

    def remove_item(
        self,
        product,
    ):

        self.cart.pop(
            str(product.pk),
            None,
        )

        self.session.modified = True

    def increase_quantity(
        self,
        product,
        quantity=1,
    ):

        current_quantity = self.cart.get(
            str(product.pk),
            0,
        )

        if quantity < 1:
            raise ValidationError("Quantity must be greater than zero.")
        new_quantity = current_quantity + quantity

        if new_quantity > product.quantity:

            raise ValidationError(f"Only {product.quantity} items available.")

        self.cart[str(product.pk)] = new_quantity

        self.session.modified = True

    def decrease_quantity(
        self,
        product,
        quantity=1,
    ):

        current_quantity = self.cart.get(
            str(product.pk),
            0,
        )

        if quantity < 1:
            raise ValidationError("Quantity must be greater than zero.")
        new_quantity = current_quantity - quantity

        if new_quantity <= 0:

            self.remove_item(product)

            return

        self.cart[str(product.pk)] = new_quantity

        self.session.modified = True

    @property
    def can_checkout(self):
        return False

    def checkout(self):
        raise ValidationError("Login is required before checkout.")

    @property
    def sellers_count(self):

        sellers = {
            item.product.seller_id
            for item in self.items
        }

        return len(sellers)

# =============================
# Order
# ============================
class Order(models.Model):
    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name="orders",
    )
    status = models.CharField(
        max_length=20,
        choices=OrderStatus.choices,
        default=OrderStatus.DRAFT,
        db_index=True,
    )
    payment_method = models.CharField(
        max_length=32,
        choices=PaymentMethod.choices,
        default=PaymentMethod.CASH_ON_DELIVERY,
    )
    payment_status = models.CharField(
        max_length=32,
        choices=PaymentStatus.choices,
        default=PaymentStatus.UNPAID,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Order #{self.pk} by {self.customer}"

    @property
    def total_price(self):
        # Is the customer still in the cart and hasn't clicked Checkout?
        if self.status == OrderStatus.DRAFT:
            # aggregate: The database calculates the value directly.
            total = self.cart_items.aggregate(
                total=Sum(
                    # F: This represents the column in the database.
                    F("quantity") * F("unit_price"),
                    # Django cannot always determine the output type, so we specify it for it using the output_field.
                    output_field=DecimalField(
                        max_digits=12,
                        decimal_places=2,
                    ),
                )
            )["total"]
            # If the basket is empty, it returns "none". Instead of returning "none", it returns "Decimal("0.00"").
            return total or Decimal("0.00")
        # seller_order__order: Give me all the OrderItems belonging to each SellerOrder belonging to this Order.
        total = OrderItem.objects.filter(seller_order__order=self).aggregate(
            total=Sum(
                F("quantity") * F("unit_price"),
                output_field=DecimalField(
                    max_digits=12,
                    decimal_places=2,
                ),
            )
        )["total"]

        return total or Decimal("0.00")

    @property
    def total_items(self):
        # This means the customer is still in the cart and the products are still inside.
        if self.status == OrderStatus.DRAFT:
            total = self.cart_items.aggregate(total=Sum("quantity"))["total"]
            return total or 0
        total = self.seller_orders.aggregate(
            # Add up the quantity field found inside items.
            total=Sum("items__quantity")
        )["total"]

        return total or 0

    # Knowing whether the order is empty or not
    # True if there are no products.
    # False if the order contains products.
    @property
    def is_empty(self):
        # The customer is still in the cart and has not checked out, and the products are still in CartItem.
        if self.status == OrderStatus.DRAFT:
            return not self.cart_items.exists()
        return not self.seller_orders.exists()

    @property
    def can_cancel(self):
        return not self.seller_orders.exclude(
            status__in=[SellerOrderStatus.PENDING, SellerOrderStatus.ACCEPTED]
        ).exists()

    @transaction.atomic
    def cancel(self):

        if not self.can_cancel:
            raise ValidationError("Order cannot be cancelled.")

        # Bring all SellerOrders except those that have already been cancelled.
        seller_orders = self.seller_orders.exclude(status=SellerOrderStatus.CANCELLED)

        # Going through each SellerOrder
        product_ids = OrderItem.objects.filter(
            seller_order__in=seller_orders
        ).values_list(
            "product_id",
            flat=True,
        )

        products = {
            p.id: p
            for p in Product.objects.select_for_update().filter(id__in=product_ids)
        }

        for seller_order in seller_orders:

            # Browse products within SellerOrder
            # for item in seller_order.items.select_related("product"):

            #     # Restocking upon order cancellation
            #     # item.product.increase_stock(item.quantity)
            #     products[item.product_id].increase_stock(item.quantity)

            # Cancel SellerOrder after product inventory is restored
            seller_order.cancel()

        # Cancel SellerOrder after product inventory is restored
        self.status = OrderStatus.CANCELLED
        self.save(update_fields=["status"])

    def update_status(self):
        ## Get unique statuses of all seller orders.
        statuses = set(self.seller_orders.values_list("status", flat=True))
        # If there are no SellerOrders
        if not statuses:
            return

        if statuses == {SellerOrderStatus.COMPLETED}:
            new_status = OrderStatus.COMPLETED

        elif statuses == {SellerOrderStatus.CANCELLED}:
            new_status = OrderStatus.CANCELLED

        elif SellerOrderStatus.COMPLETED in statuses:
            new_status = OrderStatus.PARTIALLY_COMPLETED

        else:
            new_status = OrderStatus.PENDING

        if self.status != new_status:
            self.status = new_status
            # update_fields: Only the status field happened.
            self.save(update_fields=["status"])

    @classmethod
    def get_or_create_draft(cls, customer):
        order, created = cls.objects.get_or_create(
            customer=customer,
            status=OrderStatus.DRAFT,
        )
        return order

    @transaction.atomic
    def checkout(self):
        # Checkout is only allowed for orders that are in the cart.
        # Check if the Order is in Draft Status
        if self.status != OrderStatus.DRAFT:
            raise ValidationError("Only draft orders can be checked out.")

        cart_items = self.cart_items.select_related(
            "product",
            "product__seller",
        )

        if not cart_items.exists():
            raise ValidationError("Draft order is empty.")

        # Lock products
        product_ids = cart_items.values_list(
            "product_id",
            flat=True,
        )

        products = {
            p.id: p
            for p in Product.objects.select_for_update().filter(id__in=product_ids)
        }

        # Validate stock
        for item in cart_items:

            product = products[item.product_id]

            if product.quantity < item.quantity:

                raise ValidationError(f"Not enough stock for {product.name}")

        # Create a Dictionary
        # This dictionary will retain the SellerOrders that have been created.
        seller_orders = {}

        for item in cart_items:

            seller = item.product.seller
            seller_pk = seller.pk

            seller_order = seller_orders.get(seller_pk)

            if seller_order is None:

                seller_order = SellerOrder.objects.create(
                    order=self,
                    seller=seller,
                    delivery_free=seller.delivery_free,
                )

                seller_orders[seller_pk] = seller_order

            OrderItem.objects.create(
                seller_order=seller_order,
                product=item.product,
                quantity=item.quantity,
                unit_price=item.unit_price,
            )

            # Stock reduction
            products[item.product_id].reduce_stock(item.quantity)

        self.cart_items.all().delete()
        self.status = OrderStatus.PENDING
        self.payment_status = PaymentStatus.UNPAID

        self.save(update_fields=["status","payment_status",])

        ## Return all seller orders as a list.
        return list(seller_orders.values())

    # ===================================
    # CART ITEMS ACCESS
    # ===================================
    ## Return cart items with related product and seller for better performance.
    @property
    def cart_items_qs(self):
        return self.cart_items.select_related("product", "product__seller")

    @property
    def items(self):
        return self.cart_items_qs

    @property
    def can_checkout(self):
        return 
    

    def add_item(self, product, quantity=1):
        return CartItem.add_item(
            order=self,
            product=product,
            quantity=quantity,
        )

    def increase_quantity(self, product, quantity=1):
        item = self.cart_items.filter(product_id=product.id).first()

        if not item:
            raise ValidationError("Item not found in cart")
        item.increase_quantity(quantity)

    def decrease_quantity(self, product, quantity=1):
        item = self.cart_items.filter(product_id=product.id).first()

        if not item:
            raise ValidationError("Item not found in cart")
        item.decrease_quantity(quantity)

    def remove_item(self, product):
        item = self.cart_items.filter(product_id=product.id).first()
        if not item:
            raise ValidationError("Item not found in cart")
        item.remove_item()

    # ===================================
    # GROUP ITEMS BY SELLER
    # ===================================
    # This function is responsible for grouping basket products by seller.
    @property
    def grouped_by_seller(self):

        groups = defaultdict(list)

        for item in self.cart_items_qs:

            groups[item.product.seller].append(item)

        return groups

    # ===================================
    # SELLER SUBTOTAL
    # ===================================
    # Calculating the subtotal for a specific vendor's products
    def seller_subtotal(self, seller):
        # It retrieves all items in the basket belonging to this seller only.
        items = self.cart_items_qs.filter(product__seller=seller)
        # It collects the prices of all products from this seller.
        return sum(item.total_price for item in items) or Decimal("0.00")

    # ===================================
    # SELLER DELIVERY FEE
    # ===================================
    # Returning delivery fees for a specific seller
    def seller_delivery_free(self, seller):
        return seller.delivery_free or Decimal("0.00")

    # ===================================
    # SELLER TOTAL
    # ===================================
    # Calculate the total for each seller
    def seller_total(self, seller):
        return self.seller_subtotal(seller) + self.seller_delivery_free(seller)

    # ===================================
    # CART SUBTOTAL (ALL ITEMS)
    # ===================================
    # Calculating the total amount of basket items
    @property
    def subtotal(self):
        return sum(
            item.total_price
            for item in self.cart_items_qs.select_related("product", "product__seller")
        ) or Decimal("0.00")

    # ===================================
    # TOTAL DELIVERY (ALL SELLERS)
    # ===================================
    # Calculate the total delivery fees for all sellers
    @property
    def total_delivery_free(self):
        sellers = {
            item.product.seller
            for item in self.cart_items_qs.select_related("product", "product__seller")
        }
        return sum(s.delivery_free for s in sellers) or Decimal("0.00")

    # ===================================
    # GRAND TOTAL
    # ===================================
    # Final calculation of the order
    @property
    def grand_total(self):
        return self.subtotal + self.total_delivery_free

    @transaction.atomic
    def merge_session_cart(self, session_cart):

        if self.status != OrderStatus.DRAFT:
            raise ValidationError("Cart merge is only allowed for draft orders.")

        for product_id, quantity in session_cart.cart.items():

            product = Product.objects.filter(pk=product_id).first()

            #The product has been removed from the database.
            if not product:
                continue

            self.add_item(
                product=product,
                quantity=quantity,
            )

        session_cart.cart.clear()
        session_cart.session.modified = True
    

    @classmethod
    def total_orders(cls):
        return cls.objects.exclude(
            status=OrderStatus.DRAFT
        ).count()

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "Orders"
        indexes = [
            models.Index(fields=["customer"]),
            models.Index(fields=["payment_status"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["customer", "status"],
                condition=models.Q(status=OrderStatus.DRAFT),
                name="unique_draft_order_per_customer",
            ),
        ]
        
    @property
    def total_amount(self):
        return sum(
            seller_order.total_price
            for seller_order in self.seller_orders.all()
        )
    @property
    def sellers_count(self):

        sellers = {
            item.product.seller_id
            for item in self.cart_items_qs
        }

        return len(sellers)


# ==============================
# Cart Item (Draft Order)
# =============================
class CartItem(models.Model):
    order = models.ForeignKey("Order",related_name="cart_items",on_delete=models.CASCADE,db_index=True,)
    product = models.ForeignKey("products.Product",related_name="cart_items",on_delete=models.PROTECT,db_index=True,)
    quantity = models.PositiveIntegerField(default=1,validators=[MinValueValidator(1)],)
    unit_price = models.DecimalField(max_digits=10,decimal_places=2,)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

        constraints = [
            models.UniqueConstraint(
                fields=["order", "product"],
                name="unique_product_per_draft_order",
            )
        ]

    def __str__(self):
        return f"{self.quantity} x {self.product.name}"

    # Calculating the total price per item in the cart
    @property
    def total_price(self):
        return Decimal(self.quantity) * self.unit_price

    # Add product to cart
    @classmethod
    # @transaction.atomic
    def add_item(cls, order, product, quantity=1):
        # Make sure the Draft order
        if order.status != OrderStatus.DRAFT:
            raise ValidationError("Items can only be added to draft orders.")

        if quantity < 1:
            raise ValidationError("Quantity must be greater than zero.")

        # Checking the quantity
        if quantity > product.quantity:
            raise ValidationError(f"Only {product.quantity} items available in stock.")

        # Create or fetch the element
        item, created = cls.objects.get_or_create(
            order=order,
            product=product,
            defaults={
                "quantity": quantity,
                "unit_price": product.price,
            },
        )

        if not created:

            new_quantity = item.quantity + quantity

            if new_quantity > product.quantity:
                raise ValidationError(
                    f"Only {product.quantity} items available in stock."
                )

            item.quantity = new_quantity

            item.unit_price = product.price

            item.save(
                update_fields=[
                    "quantity",
                    "unit_price",
                ]
            )

        return item

    @transaction.atomic
    def increase_quantity(self, quantity=1):

        if quantity < 1:
            raise ValidationError("Quantity must be greater than zero.")
        if self.quantity + quantity > self.product.quantity:
            raise ValidationError(
                f"Only {self.product.quantity} items available in stock."
            )

        self.quantity += quantity

        self.save(
            update_fields=[
                "quantity",
            ]
        )

    @transaction.atomic
    def decrease_quantity(self, quantity=1):

        if quantity < 1:
            raise ValidationError("Quantity must be greater than zero.")

        new_quantity = self.quantity - quantity

        if new_quantity <= 0:

            self.delete()

            return

        self.quantity = new_quantity

        self.save(
            update_fields=[
                "quantity",
            ]
        )

    def remove_item(self):
        self.delete()

# ==============================
# Seller Order
# ==============================
class SellerOrder(models.Model):
    order = models.ForeignKey(
        Order, related_name="seller_orders", on_delete=models.CASCADE, db_index=True
    )
    seller = models.ForeignKey(
        "accounts.Seller",
        related_name="seller_orders",
        on_delete=models.PROTECT,
        db_index=True,
    )
    status = models.CharField(
        max_length=32,
        choices=SellerOrderStatus.choices,
        default=SellerOrderStatus.PENDING,
        db_index=True,
    )
    # Snapshot of the seller's delivery fee at purchase time
    delivery_free = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "Seller Orders"
        constraints = [
            models.UniqueConstraint(
                fields=["order", "seller"],
                name="unique_seller_per_order",
            )
        ]

    def __str__(self):
        return f"SellerOrder #{self.pk} - {self.seller} for Order #{self.order_id}"

    @property
    def subtotal(self):
        return self.items.aggregate(
            total=Sum(
                F("quantity") * F("unit_price"),
                output_field=DecimalField(
                    max_digits=12,
                    decimal_places=2,
                ),
            )
        )["total"] or Decimal("0.00")

    @property
    # -> Decimal: The Type Hint is a tool that helps specify the type of return for a function.
    def total_price(self) -> Decimal:
        # or Decimal("0.00"): If the value is None or empty → consider it 0.00 to avoid an addition error
        return (self.subtotal or Decimal("0.00")) + (
            self.delivery_free or Decimal("0.00")
        )

    # State change function
    # You can only move to a specific state from a predetermined state.
    # The function starts _ :Because it is an internal function, it is not supposed to be used outside of a class.
    def _change_status(self, from_statuses, to_status):
        if self.status not in from_statuses:
            raise ValidationError(
                f"Invalid status transition: {self.status} -> {to_status}"
            )

        self.status = to_status
        self.save(update_fields=["status"])

    # Seller request acceptance function
    def accept(self):
        self._change_status([SellerOrderStatus.PENDING], SellerOrderStatus.ACCEPTED)
        self.order.update_status()

    def process(self):
        self._change_status([SellerOrderStatus.ACCEPTED], SellerOrderStatus.PROCESSING)
        self.order.update_status()

    def complete(self):
        self._change_status([SellerOrderStatus.PROCESSING], SellerOrderStatus.COMPLETED)
        self.order.update_status()

    # Seller order cancellation function
    # Cancellation is only possible at certain stages.
    # Cancel a seller's order only if it is in PENDING or ACCEPTED status, then update the overall order status.
    @transaction.atomic
    def cancel(self):

        self._change_status(
            [
                SellerOrderStatus.PENDING,
                SellerOrderStatus.ACCEPTED,
            ],
            SellerOrderStatus.CANCELLED,
        )

        product_ids = self.items.values_list(
            "product_id",
            flat=True,
        )

        products = {
            product.id: product
            for product in Product.objects.select_for_update().filter(
                id__in=product_ids
            )
        }

        for item in self.items.select_related("product"):

            products[item.product_id].increase_stock(item.quantity)

        self.order.update_status()


# ==============================
# Order Item
# ==============================
class OrderItem(models.Model):
    seller_order = models.ForeignKey(
        SellerOrder, related_name="items", on_delete=models.CASCADE, db_index=True
    )
    product = models.ForeignKey(
        "products.Product",
        related_name="order_items",
        on_delete=models.PROTECT,
        db_index=True,
    )
    quantity = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
    )
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "Order Items"

    def __str__(self):
        return f"{self.quantity} x {self.product} @ {self.unit_price}"

    @property
    def total_price(self) -> Decimal:
        return Decimal(self.quantity) * (self.unit_price or Decimal("0.00"))
    

