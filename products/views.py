from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from .models import *
from .forms import ProductCreateForm, ProductUpdateForm, ProductSearchForm
from django.db import transaction
from django.http import JsonResponse
from django.template.loader import render_to_string
from django.db.models import Avg
from interactions.models import Favorite
from orders.models import OrderItem

def product_list(request):
    form = ProductSearchForm(request.GET)

    products = (
        Product.visible()
        .select_related("category", "seller")
        .prefetch_related("images")
    )

    if form.is_valid():
        products = Product.search_products(
            form.cleaned_data
        ).prefetch_related("images")

    # ترتيب المنتجات حسب أعلى تقييم
    sort = request.GET.get("sort")

    if sort == "top_rated":
        products = products.annotate(
            avg_rating=Avg("reviews__rating")
        ).order_by("-avg_rating")

    favorite_product_ids = []

    if request.user.is_authenticated and request.user.is_customer:
        favorite_product_ids = list(
            Favorite.objects.filter(
                customer=request.user.customer
            ).values_list(
                "product_id",
                flat=True,
            )
        )
    search = request.GET.get("search")

    if search:
        products = products.filter(
            Q(name__icontains=search) |
            Q(category__name__icontains=search) |
            Q(seller__store_name__icontains=search) |
            Q(description__icontains=search)
        ).distinct()
    context = {
        "products": products,
        "form": form,
        "favorite_product_ids": favorite_product_ids,
    }

    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        html = render_to_string(
            "guest/product_results.html",
            context,
            request=request,
        )

        return JsonResponse({
            "html": html,
            "count": products.count(),
        })

    return render(
        request,
        "guest/customer_product_list.html",
        context,
    )

def product_detail(request, slug):

    product = get_object_or_404(
        Product.visible()
        .select_related("category", "seller")
        .prefetch_related(
            "images",
            "reviews__customer__user",
        ),
        slug=slug,
    )

    # Bring all product reviews into one query
    reviews = product.reviews.select_related("customer__user")

    user_review = None
    can_review = False
    favorite_product_ids = []
    
    if request.user.is_authenticated and request.user.is_customer:

        # Brings up the current user rating, if available.
        user_review = reviews.filter(customer=request.user.customer).first()

        # Checks if the customer purchased the product
        # in a completed order.
        can_review = product.can_be_reviewed_by(
            request.user.customer
        )

        # Get customer favorite products
        favorite_product_ids = list(
            Favorite.objects.filter(customer=request.user.customer).values_list(
                "product_id",
                flat=True,
            )
        )

    context = {
        "product": product,
        "reviews": reviews,
        "user_review": user_review,
        "can_review": can_review,
        "favorite_product_ids": favorite_product_ids,
    }

    return render(
        request,
        "seller/product_details.html",
        context,
    )


# =========================
# Seller Views
# =========================
@login_required(login_url="authorization_error")
def seller_product_list(request):

    if not request.user.is_seller:
        return redirect("accounts:forbidden_error")

    seller = request.user.seller

    products = Product.seller_products(seller).prefetch_related("images")

    search = request.GET.get("search", "").strip()
    visibility = request.GET.get("visibility", "")

    if search:
        products = products.filter(
            Q(name__icontains=search)
            | Q(category__name__icontains=search)
            
        )

    if visibility == "visible":
        products = products.filter(is_hidden=False)

    elif visibility == "hidden":
        products = products.filter(is_hidden=True)

    context = {
        "products": products,
        "search": search,
        "visibility": visibility,
    }

    return render(request, "seller/view_products.html", context)


@login_required(login_url="authorization_error")
def product_create(request):

    if not hasattr(request.user, "seller"):
        return redirect("accounts:forbidden_error")

    seller = request.user.seller

    if request.method == "POST":
        form = ProductCreateForm(request.POST, request.FILES)

        if form.is_valid():

            images = request.FILES.getlist("images")

            if not images:
                messages.error(request, "Please upload at least one image.")
            else:
                with transaction.atomic():
                    product = form.save(seller=seller)
                    for image in images:
                        ProductImage.objects.create(product=product, image=image)

                messages.success(request, "The product was successfully created.")
                return redirect("products:seller_product_list")

    else:
        form = ProductCreateForm()

    context = {
        "form": form,
    }

    return render(request, "seller/product_form.html", context)


@login_required(login_url="authorization_error")
def product_update(request, slug):

    if not hasattr(request.user, "seller"):
        return redirect("accounts:forbidden_error")

    seller = request.user.seller

    product = get_object_or_404(Product, slug=slug, seller=seller)

    if request.method == "POST":

        form = ProductUpdateForm(request.POST, instance=product)

        if form.is_valid():

            with transaction.atomic():

                form.save()

                images = request.FILES.getlist("images")

                for image in images:
                    ProductImage.objects.create(
                        product=product,
                        image=image,
                    )

            messages.success(
                request,
                "The product was successfully updated."
            )

            return redirect("products:seller_product_list")
    else:
        form = ProductUpdateForm(instance=product)

    context = {
        "form": form,
        "product": product,
    }
    return render(request, "seller/product_form.html", context)


@login_required(login_url="authorization_error")
def product_delete(request, slug):

    if not hasattr(request.user, "seller"):
        return redirect("accounts:forbidden_error")

    seller = request.user.seller
    product = get_object_or_404(Product, slug=slug, seller=seller)

    if request.method == "POST":
        product.delete()
        messages.success(request, "The product was successfully deleted.")
        return redirect("products:seller_product_list")

    return redirect("products:seller_product_list")


@login_required(login_url="authorization_error")
def hide_show_product(request, slug):

    if not hasattr(request.user, "seller"):
        return redirect("accounts:forbidden_error")

    seller = request.user.seller
    product = get_object_or_404(Product, slug=slug, seller=seller)

    if request.method == "POST":
        if product.is_hidden:
            product.show_product()
            messages.success(request, "The product was successfully shown.")
        else:
            product.hide_product()
            messages.success(request, "The product was successfully hidden.")

    return redirect("products:seller_product_list")


# =========================
# Image Management
# =========================
@login_required(login_url="authorization_error")
def product_image_delete(request, image_id):

    if not hasattr(request.user, "seller"):
        return redirect("accounts:forbidden_error")

    seller = request.user.seller

    image = get_object_or_404(ProductImage, id=image_id, product__seller=seller)

    product_slug = image.product.slug

    if request.method == "POST":

        product = image.product

        # لا تسمح بحذف آخر صورة
        if product.images.count() <= 1:

            messages.error(
                request,
                "A product must have at least one image."
            )

        else:

            image.delete()

            messages.success(
                request,
                "The image was successfully deleted."
            )
    return redirect("products:product_update", slug=product_slug)


@login_required(login_url="authorization_error")
def product_image_set_main(request, image_id):

    if not hasattr(request.user, "seller"):
        return redirect("accounts:forbidden_error")

    seller = request.user.seller
    image = get_object_or_404(
        ProductImage,
        id=image_id,
        product__seller=seller,
    )

    product_slug = image.product.slug

    if request.method == "POST":
        # image.is_main = True
        # image.save()
        image.set_as_main()
        messages.success(request, "The main image was successfully set.")

    return redirect("products:product_update", slug=product_slug)