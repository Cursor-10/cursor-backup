from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from .models import Review, Favorite, StoreReview, SellerReviewCustomer
from products.models import Product
from accounts.models import Seller, Customer
from .forms import ReviewForm, StoreReviewForm, SellerReviewCustomerForm
from django.views.decorators.http import require_POST
from orders.models import Order
 
from django.db.models import Avg
 
 
# =========================
#  REVIEW VIEWS
# =========================
@login_required
def add_review(request, product_id):
    if not request.user.is_customer:
        return redirect("accounts:home")
 
    product = get_object_or_404(Product, id=product_id)
 
    review_exists = Review.objects.filter(
        product=product, customer=request.user.customer
    ).exists()
 
    if review_exists:
        return redirect(
            "products:product_detail",
            slug=product.slug,
        )
 
    if request.method == "POST":
 
        form = ReviewForm(request.POST, product=product, customer=request.user.customer)
 
        if form.is_valid():
            review = form.save(commit=False)
            review.product = product
            review.customer = request.user.customer
            review.save()
 
            return redirect("products:product_detail", slug=product.slug)
 
    else:
 
        form = ReviewForm()
    context = {"product": product, "form": form}
 
    return render(request, "interactions/add_review.html", context)
 
 
@login_required
def edit_review(request, review_id):
    if not request.user.is_customer:
        return redirect("accounts:forbidden_error")
    review = get_object_or_404(Review, id=review_id, customer=request.user.customer)
 
    if request.method == "POST":
 
        form = ReviewForm(
            request.POST,
            instance=review,
            product=review.product,
            customer=request.user.customer,
        )
 
        if form.is_valid():
            form.save()
            return redirect(
                "products:product_detail",
                slug=review.product.slug,
            )
 
    else:
        form = ReviewForm(
            instance=review, product=review.product, customer=request.user.customer
        )
 
    context = {"review": review, "form": form}
 
    return render(request, "customer/edit_review.html", context)
 
 
@login_required
def delete_review(request, review_id):
    if not request.user.is_customer:
        return redirect("accounts:forbidden_error")
    review = get_object_or_404(Review, id=review_id, customer=request.user.customer)
 
    # product_id = review.product.id
    product_slug = review.product.slug
    review.delete()
 
    # return redirect("product_detail", product_id=product_id)
    return redirect(
        "products:product_detail",
        slug=product_slug,
    )
 
 
# ================================
# STORE REVIEW VIEWS
# =================================
 
 
@login_required
def add_store_review(request, seller_id):
    if not request.user.is_customer:
        return redirect("accounts:forbidden_error")
    seller = get_object_or_404(Seller, id=seller_id)
 
    review_exists = StoreReview.objects.filter(
        seller=seller, customer=request.user.customer
    ).exists()
    if review_exists:
        return redirect("store_detail", seller_id=seller.id)
 
    if request.method == "POST":
 
        form = StoreReviewForm(
            request.POST, seller=seller, customer=request.user.customer
        )
        if form.is_valid():
            review = form.save(commit=False)
            review.seller = seller
            review.customer = request.user.customer
            review.save()
 
            return redirect("store_detail", seller_id=seller.id)
 
    else:
        form = StoreReviewForm()
    context = {"seller": seller, "form": form}
 
    return render(request, "interactions/add_store_review.html", context)
 
 
@login_required
def edit_store_review(request, review_id):
    if not request.user.is_customer:
        return redirect("accounts:forbidden_error")
    review = get_object_or_404(
        StoreReview, id=review_id, customer=request.user.customer
    )
 
    if request.method == "POST":
 
        form = StoreReviewForm(
            request.POST,
            instance=review,
            seller=review.seller,
            customer=request.user.customer,
        )
 
        if form.is_valid():
            form.save()
            return redirect("store_detail", seller_id=review.seller.id)
 
    else:
        form = StoreReviewForm(
            instance=review, seller=review.seller, customer=request.user.customer
        )
    context = {"review": review, "form": form}
 
    return render(request, "interactions/edit_store_review.html", context)
 
 
@login_required
def delete_store_review(request, review_id):
 
    if not request.user.is_customer:
        return redirect("accounts:forbidden_error")
 
    review = get_object_or_404(
        StoreReview, id=review_id, customer=request.user.customer
    )
 
    seller_id = review.seller.id
    review.delete()
 
    return redirect("store_detail", seller_id=seller_id)
 
 
# =============================
# SELLER REVIEW CUSTOMER VIEWS
# =============================
 
 
@login_required
def add_customer_review(request, customer_id):
    if not request.user.is_seller:
        return redirect("accounts:forbidden_error")
    customer = get_object_or_404(Customer, id=customer_id)
 
    seller = request.user.seller
 
    review_exists = SellerReviewCustomer.objects.filter(
        seller=seller, customer=customer
    ).exists()
 
    if review_exists:
        return redirect("interactions:customer_profile", customer_id=customer.id)
 
    if request.method == "POST":
 
        form = SellerReviewCustomerForm(request.POST, seller=seller, customer=customer)
 
        if form.is_valid():
            review = form.save(commit=False)
            review.seller = seller
            review.customer = customer
            review.save()
 
            return redirect("customer_detail", customer_id=customer.id)
 
    else:
        form = SellerReviewCustomerForm()
    context = {"customer": customer, "form": form}
 
    return render(request, "interactions/add_customer_review.html", context)
 
 
@login_required
def edit_customer_review(request, review_id):
    if not request.user.is_seller:
        return redirect("accounts:forbidden_error")
    review = get_object_or_404(
        SellerReviewCustomer, id=review_id, seller=request.user.seller
    )
 
    if request.method == "POST":
 
        form = SellerReviewCustomerForm(
            request.POST,
            instance=review,
            seller=request.user.seller,
            customer=review.customer,
        )
 
        if form.is_valid():
            form.save()
            return redirect(
                "interactions:customer_profile", customer_id=review.customer.id
            )
 
    else:
        form = SellerReviewCustomerForm(
            instance=review, seller=request.user.seller, customer=review.customer
        )
 
    context = {"review": review, "form": form}
 
    return render(request, "interactions/edit_customer_review.html", context)
 
 
@login_required
def delete_customer_review(request, review_id):
    if not request.user.is_seller:
        return redirect("accounts:forbidden_error")
    review = get_object_or_404(
        SellerReviewCustomer, id=review_id, seller=request.user.seller
    )
 
    if request.method == "POST":
        customer_id = review.customer.id
        review.delete()
        return redirect(
            "interactions:customer_profile",
            customer_id=customer_id
        )
 
    customer_id = review.customer.id
    review.delete()
 
    return redirect("interactions:customer_profile", customer_id=customer_id)
 
 
# ==========================
# FAVORITE VIEWS
# ==========================
 
 
@login_required
def favorite_list(request):
    if not request.user.is_customer:
        return redirect("accounts:forbidden_error")
    favorites = Favorite.objects.filter(customer=request.user.customer).select_related(
        "product"
    )
 
    context = {"favorites": favorites}
 
    return render(request, "customer/favorite_list.html", context)
 
 
@login_required
@require_POST
def toggle_favorite(request, product_id):
 
    if not request.user.is_customer:
        if request.headers.get("x-requested-with") == "XMLHttpRequest":
            return JsonResponse(
                {"success": False, "message": "Access denied."},
                status=403,
            )
        return redirect("accounts:forbidden_error")
 
    product = get_object_or_404(Product, id=product_id)
 
    favorite, created = Favorite.objects.get_or_create(
        customer=request.user.customer,
        product=product,
    )
 
    if not created:
        favorite.delete()
 
    is_favorite = Favorite.objects.filter(
        customer=request.user.customer,
        product=product,
    ).exists()

    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        return JsonResponse(
            {
                "success": True,
                "is_favorite": is_favorite,
            }
        )

    return redirect(request.META.get("HTTP_REFERER", "/"))
 
 
# def customer_reviews(request, customer_id):
 
#     customer = get_object_or_404(Customer, id=customer_id)
 
#     reviews = SellerReviewCustomer.objects.filter(customer=customer).select_related(
#         "seller"
#     )
 
#     return render(
#         request,
#         "seller/customer_reviews.html",
#         {
#             "customer": customer,
#             "reviews": reviews,
#         },
#     )
 
 
@login_required
def customer_profile(request, customer_id):
 
    if not request.user.is_seller:
        return redirect("accounts:forbidden_error")
 
    seller = request.user.seller
    customer = get_object_or_404(Customer, id=customer_id)
 
    orders = Order.objects.filter(
        customer=customer, seller_orders__seller=seller
    ).distinct()
 
    if not orders.exists():
        return redirect("accounts:forbidden_error")
 
    reviews = SellerReviewCustomer.objects.filter(customer=customer).select_related(
        "seller"
    )
 
    my_review = SellerReviewCustomer.objects.filter(
        seller=seller, customer=customer
    ).first()
 
    can_review = Order.objects.filter(
        customer=customer,
        seller_orders__seller=seller,
        status="completed",
    ).exists()
 
    other_reviews = (
        SellerReviewCustomer.objects.filter(customer=customer)
        .exclude(seller=seller)
        .select_related("seller")
    )
 
    avg_rating = reviews.aggregate(avg=Avg("rating"))["avg"] or 0
 
    if request.method == "POST":
 
        if my_review:
 
            form = SellerReviewCustomerForm(
                request.POST, instance=my_review, seller=seller, customer=customer
            )
 
        else:
 
            form = SellerReviewCustomerForm(
                request.POST, seller=seller, customer=customer
            )
 
        if form.is_valid():
 
            review = form.save(commit=False)
 
            review.seller = seller
            review.customer = customer
 
            review.save()
 
            return redirect("interactions:customer_profile", customer_id=customer.id)
 
    else:
 
        if my_review:
 
            form = SellerReviewCustomerForm(
                instance=my_review, seller=seller, customer=customer
            )
 
        else:
 
            form = SellerReviewCustomerForm(seller=seller, customer=customer)
 
    context = {
        "customer": customer,
        "reviews": reviews,
        "my_review": my_review,
        "can_review": can_review,
        "other_reviews": other_reviews,
        "avg_rating": avg_rating,
        "total_reviews": reviews.count(),
        "orders": orders,
        "form": form,
    }
 
    return render(
        request,
        "seller/customer_profile.html",
        context,
    )
 
@login_required
def my_reviews(request):

    if not request.user.is_customer:
        return redirect("accounts:forbidden_error")

    product_reviews = (
        Review.objects
        .filter(customer=request.user.customer)
        .select_related("product")
    )

    store_reviews = (
        StoreReview.objects
        .filter(customer=request.user.customer)
        .select_related("seller")
    )

    context = {
        "product_reviews": product_reviews,
        "store_reviews": store_reviews,
    }

    return render(
        request,
        "customer/my_reviews.html",
        context,
    )