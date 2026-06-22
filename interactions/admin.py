from django.contrib import admin

from .models import Review, StoreReview, SellerReviewCustomer, Favorite


admin.site.register(Review)
admin.site.register(StoreReview)
admin.site.register(SellerReviewCustomer)
admin.site.register(Favorite)


