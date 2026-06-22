from django.db import models
from django.core.exceptions import ValidationError
from accounts.models import Customer, Seller
from orders.models import Order, OrderItem
from products.models import Product
 
RATE_CHOICES = [
    (1, "1 Star"),
    (2, "2 Stars"),
    (3, "3 Stars"),
    (4, "4 Stars"),
    (5, "5 Stars"),
]
 
 
# =========================
#  REVIEW MODELS
# =========================
class Review(models.Model):
 
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="reviews"
    )
 
    customer = models.ForeignKey(
        Customer, on_delete=models.CASCADE, related_name="reviews"
    )
 
    rating = models.PositiveIntegerField(choices=RATE_CHOICES,null=True,blank=True)
    comment = models.TextField(blank=True)
    is_edited = models.BooleanField(default=False)
 
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
 
    class Meta:
        # unique_together = ("product", "customer")
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["product", "customer"],
                name="unique_product_customer_review",
            )
        ]
 
    def clean(self):
 
        super().clean()
        if not self.customer_id or not self.product_id:
            return
        if not self.rating and not self.comment:
            raise ValidationError(
                "You must provide either a rating or a comment."
            )
       
        has_purchased = OrderItem.objects.filter(
            seller_order__order__customer=self.customer,
            product=self.product,
            seller_order__order__status="completed",
        ).exists()
 
        if not has_purchased:
            raise ValidationError("You can only review products you have purchased.")
 
    def save(self, *args, **kwargs):
 
        if self.pk:
            old = Review.objects.filter(pk=self.pk).first()
 
            if old and (old.rating != self.rating or old.comment != self.comment):
                self.is_edited = True
 
        self.full_clean()
        super().save(*args, **kwargs)
 
    def __str__(self):
        return f"{self.customer.user.username} - {self.product.name}"
 
 
# ============================
# Seller-Review-Customer MODEL
# ============================
 
 
class SellerReviewCustomer(models.Model):
 
    seller = models.ForeignKey(
        Seller, on_delete=models.CASCADE, related_name="given_customer_reviews"
    )
 
    customer = models.ForeignKey(
        Customer, on_delete=models.CASCADE, related_name="received_reviews"
    )
 
    rating = models.PositiveIntegerField(choices=RATE_CHOICES,null=True,blank=True)
    comment = models.TextField(blank=True)
    is_edited = models.BooleanField(default=False)
 
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
 
    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["seller", "customer"],
                name="unique_seller_customer_review",
            )
        ]
 
    def clean(self):
 
        super().clean()
 
        if not self.customer_id or not self.seller_id:
            return
 
        if not self.rating and not self.comment:
            raise ValidationError(
                "Provide a rating or a comment."
            )
 
        if self.customer.user == self.seller.user:
            raise ValidationError(
                "You cannot review yourself."
            )
 
        has_order = Order.objects.filter(
            customer=self.customer,
            seller_orders__seller=self.seller,
            status="completed",
        ).exists()
 
        if not has_order:
            raise ValidationError("Invalid review.")
   
    def save(self, *args, **kwargs):
 
        if self.pk:
 
            old = SellerReviewCustomer.objects.filter(pk=self.pk).first()
 
            if old and (old.rating != self.rating or old.comment != self.comment):
                self.is_edited = True
        self.full_clean()
        super().save(*args, **kwargs)
 
    def __str__(self):
 
        return f"{self.seller.store_name} → " f"{self.customer.user.username}"
 
 
# ===========================
# STORE-REVIEW-CUSTOMER MODEL
# ===========================
 
 
class StoreReview(models.Model):
 
    seller = models.ForeignKey(
        Seller, on_delete=models.CASCADE, related_name="seller_reviews"
    )
 
    customer = models.ForeignKey(
        Customer, on_delete=models.CASCADE, related_name="given_seller_reviews"
    )
 
    rating = models.PositiveIntegerField(choices=RATE_CHOICES,null=True,blank=True)
    is_edited = models.BooleanField(default=False)
 
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
 
    class Meta:
 
        ordering = ["-created_at"]
 
        constraints = [
            models.UniqueConstraint(
                fields=["seller", "customer"], name="unique_store_review"
            )
        ]
 
    def clean(self):
 
        has_order = Order.objects.filter(
            customer=self.customer,
            seller_orders__seller=self.seller,
            status="completed",
        ).exists()
 
        if not has_order:
            raise ValidationError("You can only review stores you purchased from.")
 
    def save(self, *args, **kwargs):
 
        if self.pk:
 
            old = StoreReview.objects.filter(pk=self.pk).first()
 
            if old and old.rating != self.rating:
                self.is_edited = True
 
        self.full_clean()
 
        super().save(*args, **kwargs)
 
    def __str__(self):
 
        return f"{self.customer.user.username} → " f"{self.seller.store_name}"
 
 
# ==========================
# FAVORITE MODEL
# ==========================
 
 
class Favorite(models.Model):
 
    customer = models.ForeignKey(
        Customer, on_delete=models.CASCADE, related_name="favorites"
    )
 
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="favorited_by"
    )
 
    created_at = models.DateTimeField(auto_now_add=True)
 
    class Meta:
        # unique_together = ("customer", "product")
        constraints = [
            models.UniqueConstraint(
                fields=["customer", "product"], name="unique_favorite"
            )
        ]
        ordering = ["-created_at"]
 
    def __str__(self):
        return f"{self.customer.user.username} - {self.product.name}"
 
 