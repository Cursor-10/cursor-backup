from django.urls import path
from . import views

app_name = "products"
urlpatterns = [

    path("", views.product_list, name="product_list"),
    
    path("seller/my-products/", views.seller_product_list, name="seller_product_list"),
    path("seller/create/", views.product_create, name="product_create"),
    path("seller/<slug:slug>/update/", views.product_update, name="product_update"),
    path("seller/<slug:slug>/delete/", views.product_delete, name="product_delete"),
    path("seller/<slug:slug>/hide-show/", views.hide_show_product, name="hide_show_product"),

    path("seller/image/<int:image_id>/delete/", views.product_image_delete, name="product_image_delete"),
    path("seller/image/<int:image_id>/set-main/", views.product_image_set_main, name="product_image_set_main"),
    path("<slug:slug>/", views.product_detail, name="product_detail"),

]
