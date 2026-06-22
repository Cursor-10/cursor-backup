from django.db import models
from django.db.models import Avg, Q, F
from django.core.validators import MinValueValidator
from accounts.models import Seller
from django.utils.text import slugify
from django.db.models.functions import Coalesce
from django.core.exceptions import ValidationError
from orders.constants import SellerOrderStatus
from django.db.models import Sum


# =========================
# Category Model
# =========================
class Category(models.Model):

    name = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        # Orders categories alphabetically by name in queries and admin panel
        ordering = ["name"]

        # Fixes plural name display in Django admin (instead of "Categorys")
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        # Removes unnecessary spaces before saving to database
        # Example: " Electronics " → "Electronics"
        self.name = self.name.strip().title()

        # Calls Django's original save method to store data in database
        super().save(*args, **kwargs)


# =========================
# Product Model
# =========================
class Product(models.Model):

    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, related_name="products"
    )
    seller = models.ForeignKey(
        Seller, on_delete=models.CASCADE, related_name="products"
    )

    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    price = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(0.01)]
    )
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    is_hidden = models.BooleanField(default=False)
    slug = models.SlugField(max_length=255, unique=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["price"]),
            models.Index(fields=["created_at"]),
            models.Index(fields=["is_hidden"]),
            models.Index(fields=["category"]),
            models.Index(fields=["seller"]),
            models.Index(fields=["slug"]),
        ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):

        # Generate slug if product is new
        if not self.slug:
            #slugify: It converts the text into a usable URL.
            base_slug = slugify(self.name)
            # Fallback if slug becomes empty
            if not base_slug:
                base_slug = "product"

            slug = base_slug
            counter = 1
            
            # Ensure slug uniqueness
            while Product.objects.filter(slug=slug).exists():

                slug = f"{base_slug}-{counter}"
                counter += 1

            self.slug = slug

        # Update slug if product name changed
        else:

            old_product = Product.objects.filter(pk=self.pk).first()

            if old_product and old_product.name != self.name:

                base_slug = slugify(self.name)
                # Fallback if slug becomes empty
                if not base_slug:
                    base_slug = "product"

                slug = base_slug
                counter = 1

                while Product.objects.filter(slug=slug).exclude(pk=self.pk).exists():

                    slug = f"{base_slug}-{counter}"
                    counter += 1

                self.slug = slug

        super().save(*args, **kwargs)

    # =========================
    # Product Rating
    # =========================

    @property
    def average_rating(self):

        return self.reviews.aggregate(avg_rating=Coalesce(Avg("rating"), 0.0))[
            "avg_rating"
        ]

    # Count total reviews using Django count() query
    # count() returns the number of related review objects
    @property
    def reviews_count(self):

        return self.reviews.count()

    # =========================
    # Stock Status
    # =========================
    # Check if product is available in stock
    # Returns True if stock is greater than 0, otherwise False
    @property
    def is_in_stock(self):

        return self.quantity > 0
    
    @property
    def main_image(self):
        return self.images.filter(is_main=True).first()

    # =========================
    # Stock Management
    # =========================
    def reduce_stock(self, quantity):

        # Check invalid quantity
        if quantity <= 0:

            raise ValidationError("Quantity must be greater than zero.")

        # Atomic stock update
        updated = Product.objects.filter(pk=self.pk, quantity__gte=quantity).update(
            quantity=F("quantity") - quantity
        )

        # If update failed
        if not updated:

            raise ValidationError("Not enough stock available.")

        # Refresh object from database
        self.refresh_from_db(fields=["quantity"])

    def increase_stock(self, quantity):

        if quantity <= 0:
            raise ValidationError("Quantity must be greater than zero.")

        Product.objects.filter(pk=self.pk).update(quantity=F("quantity") + quantity)
        self.refresh_from_db(fields=["quantity"])

    # =========================
    # Product Visibility
    # =========================

    # Hide product only if it is currently visible
    # This avoids unnecessary database updates
    def hide_product(self):

        if self.is_hidden:
            return

        Product.objects.filter(pk=self.pk).update(is_hidden=True)

        self.is_hidden = True

    # Show product only if it is currently hidden
    # This avoids unnecessary database updates

    def show_product(self):

        if not self.is_hidden:
            return

        Product.objects.filter(pk=self.pk).update(is_hidden=False)

        self.is_hidden = False

    @classmethod
    def visible(cls):
        return cls.objects.filter(is_hidden=False)

    # =========================
    # Product Search & Filter
    # =========================
    @classmethod
    def search_products(cls, data):

        products = (
            cls.visible()
            .select_related("category", "seller")
            .prefetch_related("reviews")
        )

        search = data.get("search")
        category = data.get("category")
        min_price = data.get("min_price")
        max_price = data.get("max_price")
        sort = data.get("sort")
        rating = data.get("rating")
        

        if search:

            products = products.filter(
                Q(name__icontains=search)
                | Q(seller__store_name__icontains=search)
                | Q(category__name__icontains=search)
            )

        # Filter By Category
        if category:

            products = products.filter(category_id=category)

        # Filter By Minimum Price
        if min_price is not None and min_price != "":

            products = products.filter(price__gte=min_price)

        # Filter By Maximum Price
        if max_price is not None and max_price != "":

            products = products.filter(price__lte=max_price)

        # Filter By Rating
        if rating is not None and rating != "":

            products = products.annotate(
                avg_rating=Coalesce(Avg("reviews__rating"), 0.0)
            ).filter(avg_rating__gte=rating)

        # Sorting
        if sort == "price_low":
            products = products.order_by("price")

        elif sort == "price_high":
            products = products.order_by("-price")

        else:
            products = products.order_by("-created_at")

        return products.distinct()

    # =========================
    # Seller Products
    # =========================

    # Return all products that belong to a specific seller
    # This method helps to centralize seller-related product queries
    @classmethod
    def seller_products(cls, seller):

        # return cls.objects.filter(seller=seller)
        return cls.objects.filter(seller=seller).select_related("category")

    # =========================
    # Home Page Queries
    # =========================

    @classmethod
    def newest_products(cls):
        return cls.visible().order_by("-created_at")[:10]

    @classmethod
    def top_rated_products(cls):
        # Products ordered by highest average rating
        return (
            cls.visible()
            .select_related("category", "seller")
            .prefetch_related("reviews")
            .annotate(avg_rating=Coalesce(Avg("reviews__rating"), 0.0))
            .order_by("-avg_rating")[:10]
        )
    
    def can_be_reviewed_by(self, customer):
        from orders.models import OrderItem

        return OrderItem.objects.filter(
            seller_order__order__customer=customer,
            seller_order__order__status="completed",
            product=self,
        ).exists()
    
    @classmethod
    def total_products(cls):
        return cls.visible().count()

    # =========================
    # SALES
    # =========================
    @property
    def sold_quantity(self):

        return (
            self.order_items.filter(
                seller_order__status=SellerOrderStatus.COMPLETED
            ).aggregate(
                total=Coalesce(Sum("quantity"), 0)
            )["total"]
        )


    @property
    def sales_percentage(self):

        total_quantity = self.quantity + self.sold_quantity

        if total_quantity == 0:
            return 0

        return round(
            (self.sold_quantity / total_quantity) * 100,
            1
        )
# =========================
# image Model
# =========================
class ProductImage(models.Model):

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="images")

    image = models.ImageField(upload_to="products/")
    is_main = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):

        if not self.pk and not ProductImage.objects.filter(product=self.product).exists():
            self.is_main = True

        if self.is_main:

            ProductImage.objects.filter(product=self.product, is_main=True).exclude(
                id=self.id
            ).update(is_main=False)

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.product.name} Image"

    #   return self.product.name
    def delete(self, *args, **kwargs):

        # Save product before deleting image
        product = self.product

        # Check if deleted image is the main image
        is_main_image = self.is_main

        # Delete current image
        super().delete(*args, **kwargs)

        # If deleted image was main
        # make another image main automatically
        if is_main_image:

            next_image = product.images.order_by("-is_main", "-created_at").first()

            if next_image:

                next_image.is_main = True
                next_image.save(update_fields=["is_main"])
                
    def set_as_main(self):

        self.is_main = True
        self.save()