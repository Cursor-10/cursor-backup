from django.urls import path
from . import views
 
app_name = "interactions"
 
urlpatterns = [
 
    path("reviews/add/<int:product_id>/", views.add_review, name="add_review"),
    path("reviews/edit/<int:review_id>/", views.edit_review, name="edit_review"),
    path("reviews/delete/<int:review_id>/", views.delete_review, name="delete_review"),
 
    path("store-reviews/add/<int:seller_id>/",views.add_store_review,name="add_store_review",),
    path("store-reviews/edit/<int:review_id>/",views.edit_store_review,name="edit_store_review",),
    path("store-reviews/delete/<int:review_id>/",views.delete_store_review,name="delete_store_review",),
 
    path("customer-reviews/add/<int:customer_id>/",views.add_customer_review,name="add_customer_review",),
    path("customer-reviews/edit/<int:review_id>/",views.edit_customer_review,name="edit_customer_review",),
    path("customer-reviews/delete/<int:review_id>/",views.delete_customer_review,name="delete_customer_review",),
 
    path("favorites/", views.favorite_list, name="favorite_list"),
    path("favorites/toggle/<int:product_id>/",views.toggle_favorite,name="toggle_favorite",),    
    path("customer/<int:customer_id>/profile/",views.customer_profile,name="customer_profile",),
    path(
        "my-reviews/",
        views.my_reviews,
        name="my_reviews",
    ),
]
 
 