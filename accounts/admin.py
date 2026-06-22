from django.contrib import admin
from .models import ContactMessage, User, Customer, Seller

admin.site.register(User) 
admin.site.register(Customer)
admin.site.register(Seller)
# Change site title
admin.site.site_header = "My Project Admin"
admin.site.site_title = "Admin Portal"
admin.site.index_title = "Welcome to Dashboard"



@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "email",
        "subject",
        "created_at",
    )

    search_fields = (
        "name",
        "email",
        "subject",
    )