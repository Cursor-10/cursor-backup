from django.urls import path
from . import views

app_name = "accounts"

urlpatterns = [
    path("", views.home, name="home"),
    path("register/customer/", views.register_customer, name="register_customer"),
    path("register/seller/", views.register_seller, name="register_seller"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("authorization-error/", views.authorization_error, name="authorization_error"),
    path("forbidden-error/", views.forbidden_error, name="forbidden_error"),
    path("customer/home/", views.customer_home, name="customer_home"),
    path("seller/dashboard/", views.seller_dashboard, name="seller_dashboard"),
    path("seller/profile/",views.seller_profile,name="seller_profile"),
    path("seller/profile/edit/", views.edit_seller_profile, name="edit_seller_profile"),
    path("customer/profile/", views.customer_profile, name="customer_profile"),
        path("profile/edit/", views.edit_profile, name="edit_profile"),

    path(
    'store/<int:seller_id>/',
    views.store_profile,
    name='store_profile'
    ),
    path(
    "stores/",
    views.store_list,
    name="store_list",
    ),
    path(
        "store/<int:seller_id>/",
        views.store_profile,
        name="store_profile",
    ),
]