from django.contrib.auth.models import AbstractUser
from django.contrib.auth import authenticate
from django.db import models, transaction
from django.db.models import Q
from django.urls import reverse
from decimal import Decimal
from django.db.models import Sum, F, DecimalField
from django.db.models.functions import Coalesce
from orders.constants import SellerOrderStatus
from django.db.models import Avg
from django.utils.timezone import now
class User(AbstractUser):
    email = models.EmailField(unique=True)
    profile_image = models.ImageField(
        upload_to="profiles/",
        blank=True,)
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    # Its importance lies in ensuring the function works on the class itself and not on the object.
    @classmethod
    # Ensures the success of all operations within the function
    @transaction.atomic
    def register_customer(cls, username, email, password, profile_image=None, phone_number=None):
        # create_user: using it, a new user is created.
        user = cls.objects.create_user(
            # strip(): Remove extra spaces
            username=username.strip(),
            # lower(): Convert to lowercase
            email=email.strip().lower(),
            # Password encryption is done automatically in Django
            password=password,
            # User photo (optional)
            profile_image=profile_image,
            # Phone number (optional)
            phone_number=phone_number,
        )
        # Create a new record in the Customer table
        # Link it to the created user.
        Customer.objects.create(user=user)
        return user

    @classmethod
    @transaction.atomic
    def register_seller(cls,username,email,password,store_name,business_type,store_description="",profile_image=None,phone_number=None,delivery_free=0,):
        user = cls.objects.create_user(
            # username=username,
            username=username.strip(),
            email=email.strip().lower(),
            password=password,
            profile_image=profile_image,
            phone_number=phone_number,)
        Seller.objects.create(
            user=user,
            # store_name=store_name,
            store_name=store_name.strip(),
            business_type=business_type,
            # store_description=store_description
            store_description=store_description.strip(),
            delivery_free=delivery_free,
        )
        return user

    @classmethod
    # Check login details
    def authenticate_user(cls, username_or_email, password):
        # If the user does not enter anything, the return failure is direct.
        if not username_or_email:
            return None
        username_or_email = username_or_email.strip()
        # Q: It is used to create multiple conditions such as OR
        user = cls.objects.filter(
            Q(username=username_or_email)
            | Q(email=username_or_email)
            # first(): Take only the first result; if none exists, return None.
        ).first()

        # No matching account found. Login failed.
        if not user:
            return None

        # Django checks:username, encrypted password
        return authenticate(username=user.username, password=password)

    # =========================
    # Role Check
    # =========================

    @property
    def is_customer(self):
        # hasattr(): It checks if the user has a related customer or seller object, which indicates their role.
        return hasattr(self, "customer")
    @property
    def is_seller(self):
        return hasattr(self, "seller")
    def get_redirect_url(self):
        if self.is_seller:
            # reverse(): Converts the page name into an actual link
            return reverse("accounts:seller_dashboard")
        if self.is_customer:
            return reverse("accounts:customer_home")
        return reverse("accounts:home")
    # Updating basic user data
    def update_profile(self, username, profile_image=None, phone_number=None):
        # self.username = username
        self.username = username.strip()
        # Image update (optional)
        if profile_image is not None:
            self.profile_image = profile_image
        # Phone number update (optional)
        if phone_number is not None:
            self.phone_number = phone_number
        # Save changes to the database
        # Update the current record
        self.save()
        return self
    def update_password(
        self,
        new_password,
    ):
        # set_password(): It takes care of encrypting the password and saving it in the correct format.
        self.set_password(new_password)
        self.save()
        return self
    @transaction.atomic
    def update_account(self,username,phone_number=None,profile_image=None,seller_data=None,new_password=None,):
        # Update user
        self.update_profile(username=username,phone_number=phone_number,profile_image=profile_image,)
        # Update seller data
        if self.is_seller and seller_data:
            self.seller.update_store(
                store_name=seller_data["store_name"],
                business_type=seller_data["business_type"],
                store_description=seller_data["store_description"],
                delivery_free=seller_data["delivery_free"],
            )
        # Update password
        if new_password:
            self.update_password(new_password)
        return self
    def __str__(self):
        return self.username

class Customer(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="customer")
    @classmethod
    def total_customers(cls):
        return cls.objects.count()
    def __str__(self):
        return self.user.username

class Seller(models.Model):
    BUSINESS_CHOICES = [
        ("individual", "Individual"),
        ("company", "Company"),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="seller")
    store_name = models.CharField(max_length=255, unique=True)
    business_type = models.CharField(max_length=20, choices=BUSINESS_CHOICES)
    store_description = models.TextField(blank=True)
    delivery_free = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def update_store(self,store_name,business_type,store_description,delivery_free,):
        # self.store_name = store_name
        self.store_name = store_name.strip()
        self.business_type = business_type
        # self.store_description = store_description
        self.store_description = store_description.strip()
        self.delivery_free = delivery_free
        self.save()
        return self

    def __str__(self):
        return self.store_name
    @property
    def total_products(self):
        return self.products.count()

    @property
    def active_products(self):
        return self.products.filter(is_hidden=False).count()

    @property
    def out_of_stock_products(self):
        return self.products.filter(quantity=0).count()

    @property
    def total_orders(self):
        return self.seller_orders.count()

    @property
    def completed_orders(self):
        return self.seller_orders.filter(status=SellerOrderStatus.COMPLETED).count()

    @property
    def pending_orders(self):
        return self.seller_orders.filter(status=SellerOrderStatus.PENDING).count()

    @property
    def processing_orders(self):
        return self.seller_orders.filter(status=SellerOrderStatus.PROCESSING).count()

    @property
    def products_revenue(self):

        total = self.seller_orders.filter(status=SellerOrderStatus.COMPLETED).aggregate(
            total=Coalesce(
                Sum(
                    F("items__quantity") * F("items__unit_price"),
                    output_field=DecimalField(
                        max_digits=12,
                        decimal_places=2,
                    ),
                ),
                Decimal("0.00"),
            )
        )["total"]

        return total or Decimal("0.00")

    @property
    def delivery_revenue(self):
        total = self.seller_orders.filter(status=SellerOrderStatus.COMPLETED).aggregate(
            total=Coalesce(
                Sum("delivery_free"),
                Decimal("0.00"),
            )
        )["total"]

        return total or Decimal("0.00")

    @property
    def total_revenue(self):
        return self.products_revenue + self.delivery_revenue

    def recent_orders(self, limit=5):
        return self.seller_orders.select_related("order").order_by("-created_at")[
            :limit
        ]

    @property
    def average_rating(self):

        average = self.seller_reviews.aggregate(avg=Avg("rating"))["avg"]

        return round(average, 1) if average else 0

    @property
    def years_active(self):
        return now().year - self.created_at.year

    @classmethod
    def total_sellers(cls):
        return cls.objects.count()

    # dashbord
    @property
    def total_stock(self):

        return self.products.aggregate(total=Sum("quantity"))["total"] or 0

    @property
    def revenue_this_month(self):
        current_date = now()
        revenue = self.seller_orders.filter(
            status=SellerOrderStatus.COMPLETED,
            created_at__year=current_date.year,
            created_at__month=current_date.month,
        ).aggregate(
            total=Coalesce(
                Sum(
                    F("items__quantity") * F("items__unit_price"),
                    output_field=DecimalField(
                        max_digits=12,
                        decimal_places=2,
                    ),
                ),
                Decimal("0.00"),
            )
        )[
            "total"
        ]

        return revenue or Decimal("0.00")

    @property
    def sales_growth(self):
        current_date = now()
        current_month_revenue = self.revenue_this_month
        if current_date.month == 1:
            previous_month = 12
            previous_year = current_date.year - 1

        else:
            previous_month = current_date.month - 1
            previous_year = current_date.year

        previous_month_revenue = (
            self.seller_orders.filter(
                status=SellerOrderStatus.COMPLETED,
                created_at__year=previous_year,
                created_at__month=previous_month,
            ).aggregate(
                total=Coalesce(
                    Sum(
                        F("items__quantity") * F("items__unit_price"),
                        output_field=DecimalField(
                            max_digits=12,
                            decimal_places=2,
                        ),
                    ),
                    Decimal("0.00"),
                )
            )[
                "total"
            ]
        ) or Decimal("0.00")

        if previous_month_revenue == 0:
            return 100 if current_month_revenue > 0 else 0

        growth = (
            (current_month_revenue - previous_month_revenue) / previous_month_revenue
        ) * 100

        return round(growth, 2)

    @property
    def best_selling_product(self):
        return (
            self.products.annotate(
                total_sold=Coalesce(
                    Sum(
                        "order_items__quantity",
                        filter=models.Q(
                            order_items__seller_order__status=SellerOrderStatus.COMPLETED
                        ),
                    ),
                    0,
                )
            )
            .order_by("-total_sold")
            .first()
        )

    @property
    def top_rated_product(self):
        return (
            self.products.annotate(
                avg_rating=Coalesce(
                    Avg("reviews__rating"),
                    0.0,
                )
            )
            .order_by("-avg_rating")
            .first()
        )

    @property
    def low_stock_products(self):
        return self.products.filter(
            quantity__lte=5,
            is_hidden=False,
        )
    @property
    def low_stock_count(self):
        return self.low_stock_products.count()

    def monthly_sales_chart(self):
        labels = ["Jan", "Feb", "Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec",]
        sales = []
        for month in range(1, 13):
            revenue = self.seller_orders.filter(
                status=SellerOrderStatus.COMPLETED,
                created_at__year=now().year,
                created_at__month=month,
            ).aggregate(
                total=Coalesce(
                    Sum(
                        F("items__quantity") * F("items__unit_price"),
                        output_field=DecimalField(
                            max_digits=12,
                            decimal_places=2,
                        ),
                    ),
                    Decimal("0.00"),
                )
            )[
                "total"
            ]
            sales.append(float(revenue))
        return {
            "labels": labels,
            "sales": sales,
        }
    def orders_status_chart(self):
        return {
            "labels": [
                "Pending",
                "Accepted",
                "Processing",
                "Completed",
                "Cancelled",
            ],
            "data": [
                self.seller_orders.filter(status=SellerOrderStatus.PENDING).count(),
                self.seller_orders.filter(status=SellerOrderStatus.ACCEPTED).count(),
                self.seller_orders.filter(status=SellerOrderStatus.PROCESSING).count(),
                self.seller_orders.filter(status=SellerOrderStatus.COMPLETED).count(),
                self.seller_orders.filter(status=SellerOrderStatus.CANCELLED).count(),
            ],
        }

    def top_products_chart(self, limit=5):
        products = self.products.annotate(
            total_sold=Coalesce(
                Sum(
                    "order_items__quantity",
                    filter=models.Q(
                        order_items__seller_order__status=SellerOrderStatus.COMPLETED
                    ),
                ),
                0,
            )
        ).order_by("-total_sold")[:limit]

        return {
            "labels": [product.name for product in products],
            "data": [product.total_sold for product in products],
        }
    @property
    def orders_this_month(self):
        current = now()
        return self.seller_orders.filter(
            created_at__year=current.year,
            created_at__month=current.month,
        ).count()
    @property
    def completion_rate(self):
        if self.total_orders == 0:
            return 0
        return round((self.completed_orders / self.total_orders) * 100, 2)
    @property
    def average_order_value(self):
        if self.completed_orders == 0:
            return 0
        return round(self.total_revenue / self.completed_orders, 2)

class ContactMessage(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    subject = models.CharField(max_length=200)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["-created_at"]
    def __str__(self):
        return f"{self.name} - {self.subject}"
