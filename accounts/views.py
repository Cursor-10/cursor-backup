from django.shortcuts import get_object_or_404, render, redirect
from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from decimal import Decimal
from products.models import Product, Category
from accounts.models import Seller
from django.db.models import Avg
from django.utils.timezone import now

from interactions.models import StoreReview
from orders.views import merge_session_cart
from products.models import Product
from orders.models import Order, SellerOrder, SessionCart
from django.db.models import Sum, F, DecimalField
from django.db.models.functions import Coalesce
from .forms import UserRegisterForm, SellerRegisterForm, EditProfileForm, EditSellerForm
from .models import Customer, Seller, User
from products.models import Product, Category


from django.conf import settings
from django.contrib import messages
from django.core.mail import send_mail
from django.shortcuts import render, redirect

from .forms import ContactForm
from .models import ContactMessage

# =========================
# Authorization Error
# =========================


# This function is used when the user tries to open a protected page without login.
# Example:
# If the user (guest) tries to open /customer/home/ without logging in.
#
# When it will run:
# It runs automatically from login_required(login_url="authorization_error").
#
# Input:
# request: The HTTP request sent by the browser.
#
# Output:
# It returns authorization_error.html with status code 401.
# 401 means the user is not authenticated.
def authorization_error(request):
    return render(request, "auth/authorization_error.html", status=401)


# =========================
# Forbidden Error
# =========================


# This function is used when the user is logged in,
# but does not have permission to access a specific page.
#
# Example:
# A seller tries to open /customer/home/
# or a customer tries to open /seller/dashboard/
#
# When it will run:
# It runs when we manually redirect the user to "forbidden_error".
#
# Input:
# request: The HTTP request sent by the browser.
#
# Output:
# It returns forbidden_error.html with status code 403.
# 403 means the user is authenticated but not allowed to access the page.
def forbidden_error(request):
    return render(request, "auth/forbidden_error.html", status=403)


# =========================
# Home Page
# =========================


# This function displays the landing page of the website.
#
# When it will run:
# It runs when the user opens the main route.
# Example:
# http://127.0.0.1:8000/
#
# Input:
# request: The HTTP request sent by the browser.
#
# Output:
# It returns home.html.
# def home(request):

    # sellers_count = Seller.objects.count()
    # products_count = Product.objects.count()
    # customers_count = Customer.objects.count()
    # orders_count = Order.objects.count()

    # context = {
    #     "sellers_count": sellers_count,
    #     "products_count": products_count,
    #     "customers_count": customers_count,
    #     "orders_count": orders_count,
    #     "form": ContactForm(),
    # }

    # return render(request, "home.html", context)
def home(request):

    sellers_count = Seller.objects.count()
    products_count = Product.objects.count()
    customers_count = Customer.objects.count()
    orders_count = Order.objects.count()
    cart = SessionCart(request.session)

    if request.method == "POST":

        form = ContactForm(request.POST)

        if form.is_valid():

            name = form.cleaned_data["name"]
            email = form.cleaned_data["email"]
            subject = form.cleaned_data["subject"]
            message = form.cleaned_data["message"]

            ContactMessage.objects.create(
                name=name,
                email=email,
                subject=subject,
                message=message,
            )

            full_message = f"""
New message from Contact Us form

Name: {name}
Email: {email}
Subject: {subject}

Message:
{message}
"""

            try:
                send_mail(
                    subject=f"[Contact Us] {subject}",
                    message=full_message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[settings.CONTACT_EMAIL],
                    fail_silently=False,
                )

                messages.success(
                    request,
                    "Your message has been sent successfully!"
                )

            except Exception as e:

                print("EMAIL ERROR:", str(e))

                messages.warning(
                    request,
                    "Your message was saved, but the email could not be sent."
                )

            return redirect("/#contact")

    else:
        form = ContactForm()
    featured_products = Product.objects.filter(
            is_hidden=False
    ).order_by("-created_at")[:8]

    top_sellers = Seller.objects.all()[:6]

    categories = Category.objects.all()[:8]
    context = {
        "sellers_count": sellers_count,
        "products_count": products_count,
        "customers_count": customers_count,
        "orders_count": orders_count,
        "featured_products": featured_products,
        "top_sellers": top_sellers,
        "categories": categories,
        "form": form,
        "cart_count": cart.total_items,
    }

    return render(request, "home.html", context)

# =========================
# Register Customer
# =========================


# This function is responsible for creating a new customer account.
#
# When it will run:
# 1. If the request method is GET:
#    The function displays an empty registration form.
#
# 2. If the request method is POST:
#    The function receives the submitted form data,
#    validates it,
#    creates a User,
#    creates a related Customer record,
#    logs the user in,
#    then redirects the user to the correct page.
#
# Input:
# request.POST: Contains text data such as username, email, and password.
# request.FILES: Contains uploaded files such as profile_image.
#
# Output:
# If GET:
# returns register.html with an empty form.
#
# If POST and form is valid:
# creates the customer account,
# logs in the user,
# shows success message,
# redirects to customer home.
#
# If POST and form is not valid:
# returns register.html again with form errors.
def register_customer(request):

    # Check if the user submitted the form.
    if request.method == "POST":

        # Create form object and fill it with submitted data.
        # request.POST contains normal form data.
        # request.FILES contains uploaded image files.
        form = UserRegisterForm(request.POST, request.FILES)

        # Check if all form fields are valid.
        if form.is_valid():

            # Create a new user and customer using the register_customer method in User model.
            user = User.register_customer(
                username=form.cleaned_data["username"],
                email=form.cleaned_data["email"],
                password=form.cleaned_data["password1"],
                profile_image=form.cleaned_data.get("profile_image"),
            )

            # Login the user directly after registration.
            login(request, user)

            # Show success message to the user.
            messages.success(request, "Account created successfully.")

            # Redirect the user based on their role.
            # For customer, this should redirect to customer_home.
            return redirect("accounts:customer_home")

    else:
        # If the request is GET, create an empty form.
        form = UserRegisterForm()

    # Display the registration page.
    # If the form has errors, the same form will show the errors.
    return render(request, "auth/register.html", {"form": form})


# =========================
# Register Seller
# =========================


# This function is responsible for creating a new seller account.
#
# When it will run:
# 1. If the request method is GET:
#    The function displays two empty forms:
#    - UserRegisterForm for basic user data
#    - SellerRegisterForm for store data
#
# 2. If the request method is POST:
#    The function receives the submitted user and seller data,
#    validates both forms,
#    creates a User,
#    creates a related Seller record,
#    logs the user in,
#    then redirects the user to the seller dashboard.
#
# Input:
# request.POST: Contains username, email, password, store_name, business_type, store_description.
# request.FILES: Contains uploaded profile image.
#
# Output:
# If GET:
# returns register_seller.html with empty forms.
#
# If POST and both forms are valid:
# creates the seller account,
# logs in the user,
# shows success message,
# redirects to seller dashboard.
#
# If POST and one of the forms is not valid:
# returns register_seller.html again with form errors.
def register_seller(request):

    # Check if the user submitted the seller registration form.
    if request.method == "POST":

        # This form contains user information.
        user_form = UserRegisterForm(request.POST, request.FILES)

        # This form contains seller/store information.
        seller_form = SellerRegisterForm(request.POST)

        # Both forms must be valid before creating the account.
        if user_form.is_valid() and seller_form.is_valid():

            # Create a new user and seller using the register_seller method in User model.
            user = User.register_seller(
                username=user_form.cleaned_data["username"],
                email=user_form.cleaned_data["email"],
                password=user_form.cleaned_data["password1"],
                profile_image=user_form.cleaned_data.get("profile_image"),
                store_name=seller_form.cleaned_data["store_name"],
                business_type=seller_form.cleaned_data["business_type"],
                store_description=seller_form.cleaned_data["store_description"],
                delivery_free=seller_form.cleaned_data["delivery_free"],
            )

            # Login the seller directly after registration.
            login(request, user)

            # Show success message to the seller.
            messages.success(request, "Seller account created successfully.")

            # Redirect the user based on their role.
            # For seller, this should redirect to seller_dashboard.
            return redirect("accounts:seller_dashboard")

    else:
        # If the request is GET, create empty forms.
        user_form = UserRegisterForm()
        seller_form = SellerRegisterForm()

    # Display seller registration page.
    # If there are errors, the same forms will show the errors.
    return render(
        request,
        "auth/register_seller.html",
        {"user_form": user_form, "seller_form": seller_form},
    )


# =========================
# Login
# =========================


# This function is responsible for logging the user into the website.
#
# When it will run:
# 1. If the request method is GET:
#    The function displays the login page.
#
# 2. If the request method is POST:
#    The function receives username/email and password,
#    checks if the user exists,
#    checks if the password is correct,
#    then logs the user in.
#
# Input:
# request.POST["username"]: The username or email entered by the user.
# request.POST["password"]: The password entered by the user.
#
# Output:
# If GET:
# returns login.html.
#
# If POST and login data is correct:
# logs in the user,
# shows success message,
# redirects based on user role.
#
# If POST and login data is wrong:
# shows error message,
# returns login.html again.
def login_view(request):

    # Check if the user submitted the login form.
    if request.method == "POST":

        # Get username or email from the form.
        # The input name in login.html should be name="username".
        username_or_email = request.POST.get("username", "")

        # Get password from the form.
        password = request.POST.get("password", "")

        # Use authenticate_user method from User model.
        # This method checks if username/email and password are correct.
        user = User.authenticate_user(username_or_email, password)

        # If user is found and password is correct.
        if user is not None:

            # Login the user and create a session.
            login(request, user)
            if user.is_customer:
                merge_session_cart(request)
            # Show success message.
            messages.success(request, "Login successful.")

            # Redirect the user depending on their role.
            return redirect(user.get_redirect_url())

        # If login failed, show error message.
        messages.error(request, "Invalid username/email or password.")

    # Display login page.
    return render(request, "auth/login.html")


# =========================
# Logout
# =========================


# This function is responsible for logging the user out.
#
# When it will run:
# It runs when a logged-in user opens the logout route.
# Example:
# /logout/
#
# Important:
# @login_required means only logged-in users can access this function.
#
# Input:
# request: The HTTP request sent by the browser.
#
# Output:
# Ends the user session,
# shows success message,
# redirects to home page.
@login_required
def logout_view(request):

    # End the current user session.
    logout(request)

    # Show success message after logout.
    messages.success(request, "You have been logged out.")

    # Redirect user to home page.
    return redirect("accounts:home")


# =========================
# Customer Home
# =========================


# This function displays the customer home page.
#
# When it will run:
# It runs when the user opens:
# /customer/home/
#
# Important:
# @login_required(login_url="authorization_error")
# means:
# If the user is not logged in, redirect to authorization_error page.
#
# Role check:
# If the logged-in user is not a customer,
# redirect to forbidden_error page.
#
# Input:
# request: The HTTP request sent by the browser.
#
# Output:
# If user is not logged in:
# redirects to authorization error page.
#
# If user is logged in but not customer:
# redirects to forbidden error page.
#
# If user is customer:
# returns customer/home.html with customer data.



# @login_required(login_url="authorization_error")
# def customer_home(request):

#     if not request.user.is_customer:
#         return redirect("accounts:forbidden_error")

#     featured_products = Product.objects.filter(
#         quantity__gt=0
#     ).order_by("-created_at")[:8]

#     new_products = Product.objects.filter(
#         quantity__gt=0
#     ).order_by("-created_at")[:8]

#     categories = Category.objects.all()

#     stores = Seller.objects.all()[:6]

#     context = {
#         "customer": request.user.customer,
#         "featured_products": featured_products,
#         "new_products": new_products,
#         "categories": categories,
#         "stores": stores,
#     }

#     return render(
#         request,
#         "customer/home.html",
#         context,
#     )


@login_required(login_url="authorization_error")
def customer_home(request):

    if not request.user.is_customer:
        return redirect("accounts:forbidden_error")
    order = Order.get_or_create_draft(request.user.customer)
    context = {
        "customer": request.user.customer,

        "featured_products": Product.objects.all()[:6],

        "new_products": Product.objects.order_by("-created_at")[:8],

        "featured_stores": Seller.objects.all()[:4],
        "categories": Category.objects.all(),
        "top_rated_products": Product.top_rated_products()[:8],
        "cart_count": order.total_items,
    }

    return render(
        request,
        "customer/home.html",
        context,
    )
# =========================
# Seller Dashboard
# =========================


# This function displays the seller dashboard page.
#
# When it will run:
# It runs when the user opens:
# /seller/dashboard/
#
# Important:
# @login_required(login_url="authorization_error")
# means:
# If the user is not logged in, redirect to authorization_error page.
#
# Role check:
# If the logged-in user is not a seller,
# redirect to forbidden_error page.
#
# Input:
# request: The HTTP request sent by the browser.
#
# Output:
# If user is not logged in:
# redirects to authorization error page.
#
# If user is logged in but not seller:
# redirects to forbidden error page.
#
# If user is seller:
# returns seller/dashboard.html with seller data.
@login_required(login_url="accounts:authorization_error")
def seller_dashboard(request):
 
    if not request.user.is_seller:
        return redirect("accounts:forbidden_error")
 
    seller = request.user.seller
 
    chart_data = seller.monthly_sales_chart()
   
    orders_chart = seller.orders_status_chart()
 
    products_chart = seller.top_products_chart()
 
    context = {
    "seller": seller,
 
    # products
    "total_products": seller.total_products,
    "active_products": seller.active_products,
    "out_of_stock": seller.out_of_stock_products,
    "total_stock": seller.total_stock,
 
    # orders
    "total_orders": seller.total_orders,
    "completed_orders": seller.completed_orders,
    "pending_orders": seller.pending_orders,
    "processing_orders": seller.processing_orders,
    "orders_this_month": seller.orders_this_month,
    "completion_rate": seller.completion_rate,
 
    # revenue
    "total_revenue": seller.total_revenue,
    "products_revenue": seller.products_revenue,
    "delivery_revenue": seller.delivery_revenue,
    "revenue_this_month": seller.revenue_this_month,
    "sales_growth": seller.sales_growth,
    "average_order_value": seller.average_order_value,
 
    # rating
    "average_rating": seller.average_rating,
    "years_active": seller.years_active,
 
    # widgets
    "best_selling_product": seller.best_selling_product,
    "top_rated_product": seller.top_rated_product,
 
    # alerts
    "low_stock_products": seller.low_stock_products,
    "low_stock_count": seller.low_stock_count,
 
    "recent_orders": seller.recent_orders(),
 
    # charts
    "monthly_labels": chart_data["labels"],
    "monthly_sales": chart_data["sales"],
 
    "orders_labels": orders_chart["labels"],
    "orders_data": orders_chart["data"],
 
    "products_labels": products_chart["labels"],
    "products_data": products_chart["data"],
}
 
    return render(
        request,
        "seller/dashboard.html",
        context,
    )
 
 
# =========================
# Profile
# =========================
@login_required
def customer_profile(request):

    customer = request.user.customer
    last_order = request.user.customer.orders.order_by("-created_at").first()
    context = {
        "customer": customer,
        "last_order": last_order,
    }

    return render(request, "customer/profile.html", context)


@login_required
def seller_profile(request):

    seller = request.user.seller
    
    # =========================
    # STORE RATING
    # =========================

    average_rating = seller.seller_reviews.aggregate(
        avg=Avg("rating")
    )["avg"]


    if average_rating:
        average_rating = round(average_rating, 1)
    else:
        average_rating = 0



    # =========================
    # PRODUCTS COUNT
    # =========================

    total_products = Product.objects.filter(
        seller=seller
    ).count()



    # =========================
    # YEARS ACTIVE
    # =========================

    years_active = now().year - seller.created_at.year



    context = {

        "seller": seller,

        "average_rating": average_rating,

        "total_products": total_products,

        "years_active": years_active,
    }


    return render(
        request,
        "seller/seller_profile.html",
        context
    )


@login_required
def edit_profile(request):

    user = request.user
    if request.method == "POST":

        profile_form = EditProfileForm(
            request.POST,
            request.FILES,
            instance=user,
        )

        profile_valid = profile_form.is_valid()

        # الافتراضي
        password_form = None
        password_valid = True

        seller_form = None
        seller_valid = True

        # Seller
        if user.is_seller:
            seller_form = EditSellerForm(
                request.POST,
                instance=user.seller,
            )
            seller_valid = seller_form.is_valid()

        # Password (اختياري)
        if (
            request.POST.get("old_password")
            or request.POST.get("new_password1")
            or request.POST.get("new_password2")
        ):
            password_form = PasswordChangeForm(user, request.POST)
            password_valid = password_form.is_valid()

        # حفظ البيانات
        if profile_valid and seller_valid and password_valid:

            user.update_profile(
                username=profile_form.cleaned_data["username"],
                # email=user.email,
                profile_image=profile_form.cleaned_data.get("profile_image"),
            )

            if user.is_seller:
                user.seller.update_store(
                    store_name=seller_form.cleaned_data["store_name"],
                    business_type=seller_form.cleaned_data["business_type"],
                    store_description=seller_form.cleaned_data["store_description"],
                    delivery_free=seller_form.cleaned_data["delivery_free"],
                )

            # تغيير كلمة المرور فقط إذا تم إدخالها
            if password_form:
                user = password_form.save()
                update_session_auth_hash(request, user)

            messages.success(request, "Profile updated successfully.")
            return redirect("accounts:customer_profile")

    else:

        profile_form = EditProfileForm(instance=user)
        password_form = PasswordChangeForm(user)

        password_form.fields["old_password"].required = False
        password_form.fields["new_password1"].required = False
        password_form.fields["new_password2"].required = False

        seller_form = None

        if user.is_seller:
            seller_form = EditSellerForm(instance=user.seller)

    return render(
        request,
        "customer/edit_profile.html",
        {
            "profile_form": profile_form,
            "seller_form": seller_form,
            "password_form": password_form,
            
        },
    )


@login_required(login_url="accounts:authorization_error")
def edit_seller_profile(request):

    if not request.user.is_seller:
        return redirect("accounts:forbidden_error")

    user = request.user
    seller = user.seller

    if request.method == "POST":

        user_form = EditProfileForm(
            request.POST,
            request.FILES,
            instance=user,
        )

        seller_form = EditSellerForm(
            request.POST,
            instance=seller,
        )

        password_form = PasswordChangeForm(
            user,
            request.POST,
        )

        user_valid = user_form.is_valid()
        seller_valid = seller_form.is_valid()

        password_valid = (
            password_form.is_valid() if request.POST.get("new_password1") else True
        )

        if user_valid and seller_valid and password_valid:

            # Update User
            user.update_profile(
                username=user_form.cleaned_data["username"],
                profile_image=user_form.cleaned_data.get("profile_image"),
                phone_number=user_form.cleaned_data.get("phone_number"),
            )

            # Update Seller
            seller.update_store(
                store_name=seller_form.cleaned_data["store_name"],
                business_type=seller_form.cleaned_data["business_type"],
                store_description=seller_form.cleaned_data["store_description"],
                delivery_free=seller_form.cleaned_data["delivery_free"],
            )

            # Update Password
            if request.POST.get("new_password1"):

                user.update_password(password_form.cleaned_data["new_password1"])

                update_session_auth_hash(
                    request,
                    user,
                )

            messages.success(request, "Profile updated successfully.")

            return redirect("accounts:seller_profile")

    else:

        user_form = EditProfileForm(
            instance=user,
        )

        seller_form = EditSellerForm(
            instance=seller,
        )

        password_form = PasswordChangeForm(
            user,
        )

    context = {
        "user_form": user_form,
        "seller_form": seller_form,
        "password_form": password_form,
        "seller": seller,
    }

    return render(
        request,
        "seller/edit_seller_profile.html",
        context,
    )



from django.db.models import Avg
from interactions.models import StoreReview
from interactions.forms import StoreReviewForm


def store_profile(request, seller_id):

    seller = get_object_or_404(Seller, id=seller_id)

    reviews = StoreReview.objects.filter(
        seller=seller
    ).select_related(
        "customer__user"
    )

    avg_rating = reviews.aggregate(avg=Avg("rating"))["avg"] or 0

    total_reviews = reviews.count()

    my_review = None
    can_review = False
    form = None

    if request.user.is_authenticated and request.user.is_customer:

        my_review = StoreReview.objects.filter(
            seller=seller,
            customer=request.user.customer
        ).first()

        can_review = Order.objects.filter(
            customer=request.user.customer,
            seller_orders__seller=seller,
            status="completed"
        ).exists()

        if request.method == "POST" and can_review:

            if my_review:

                form = StoreReviewForm(
                    request.POST,
                    instance=my_review,
                    seller=seller,
                    customer=request.user.customer
                )

            else:

                form = StoreReviewForm(
                    request.POST,
                    seller=seller,
                    customer=request.user.customer
                )

            if form.is_valid():

                review = form.save(commit=False)
                review.seller = seller
                review.customer = request.user.customer
                review.save()

                return redirect(
                    "accounts:store_profile",
                    seller_id=seller.id
                )

        else:

            if my_review:

                form = StoreReviewForm(
                    instance=my_review,
                    seller=seller,
                    customer=request.user.customer
                )

            else:

                form = StoreReviewForm(
                    seller=seller,
                    customer=request.user.customer
                )

    context = {
        "seller": seller,
        "reviews": reviews,
        "avg_rating": avg_rating,
        "total_reviews": total_reviews,
        "my_review": my_review,
        "can_review": can_review,
        "form": form,
    }

    return render(
        request,
        "guest/store_profile.html",
        context,
    )




def store_list(request):

    stores = Seller.objects.all()

    purchased_seller_ids = []

    if request.user.is_authenticated and request.user.is_customer:

        purchased_seller_ids = (
            Order.objects.filter(
                customer=request.user.customer,
                status="completed"
            )
            .values_list("seller_orders__seller_id", flat=True)
            .distinct()
        )

    context = {
        "stores": stores,
        "purchased_seller_ids": purchased_seller_ids,
    }

    return render(
        request,
        "customer/store_list.html",
        context,
    )






# from django.shortcuts import render, get_object_or_404
# from django.db.models import Avg

# from products.models import Product
# from interactions.models import StoreReview
# from orders.models import Order
# from .models import Seller


def store_profile(request, seller_id):

    seller = get_object_or_404(Seller, id=seller_id)

    products = Product.objects.filter(
        seller=seller
    )

    reviews = StoreReview.objects.filter(
        seller=seller
    ).select_related(
        "customer__user"
    )

    avg_rating = reviews.aggregate(
        avg=Avg("rating")
    )["avg"] or 0

    total_reviews = reviews.count()

    can_review = False
    user_review = None

    if request.user.is_authenticated and request.user.is_customer:

        can_review = Order.objects.filter(
            customer=request.user.customer,
            seller_orders__seller=seller,
            status="completed",
        ).exists()

        user_review = StoreReview.objects.filter(
            seller=seller,
            customer=request.user.customer,
        ).first()

    context = {
        "seller": seller,
        "products": products,
        "reviews": reviews,
        "avg_rating": avg_rating,
        "total_reviews": total_reviews,
        "can_review": can_review,
        "user_review": user_review,
    }

    return render(
        request,
        "guest/store_profile.html",
        context,
    )


# def contact_us(request):

#     if request.method == "POST":

#         form = ContactForm(request.POST)

#         if form.is_valid():

#             name = form.cleaned_data["name"]
#             email = form.cleaned_data["email"]
#             subject = form.cleaned_data["subject"]
#             message = form.cleaned_data["message"]

#             # حفظ الرسالة في قاعدة البيانات
#             ContactMessage.objects.create(
#                 name=name,
#                 email=email,
#                 subject=subject,
#                 message=message,
#             )

#             full_message = f"""
# New message from Contact Us form

# Name: {name}
# Email: {email}
# Subject: {subject}

# Message:
# {message}
# """

#             try:
#                 send_mail(
#                     subject=f"[Contact Us] {subject}",
#                     message=full_message,
#                     from_email=settings.DEFAULT_FROM_EMAIL,
#                     recipient_list=[settings.CONTACT_EMAIL],
#                     fail_silently=False,
#                 )

#                 messages.success(
#                     request,
#                     "Your message has been sent successfully!"
#                 )

#             except Exception as e:

#                 print("EMAIL ERROR:", str(e))

#                 messages.warning(
#                     request,
#                     "Your message was saved, but the email could not be sent."
#                 )

#             return redirect("home#contact")

#     else:
#         form = ContactForm()

#     # return render(
#     #     request,
#     #     "guest/contact_us.html",
#     #     {"form": form}
#     # )