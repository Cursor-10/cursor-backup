from django import forms
from django.core.exceptions import ValidationError
 
from .models import Review, StoreReview, SellerReviewCustomer
 
 
class ReviewForm(forms.ModelForm):
 
    def __init__(self, *args, product=None, customer=None, **kwargs):
        super().__init__(*args, **kwargs)
 
        self.product = product
        self.customer = customer
 
        self.fields["rating"].required = False
        self.fields["comment"].required = False
 
    class Meta:
        model = Review
 
        fields = [
            "rating",
            "comment",
        ]
 
    def clean(self):
 
        cleaned_data = super().clean()
 
        if self.product and self.customer:
 
            qs = Review.objects.filter(product=self.product, customer=self.customer)
 
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
 
            if qs.exists():
 
                raise ValidationError("You already reviewed this product.")
 
        return cleaned_data
 
 
class StoreReviewForm(forms.ModelForm):
    def __init__(self, *args, seller=None, customer=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.seller = seller
        self.customer = customer
 
        self.fields["rating"].required = False
 
    class Meta:
        model = StoreReview
 
        fields = [
            "rating",
        ]
 
    def clean(self):
        cleaned_data = super().clean()
 
        if self.seller and self.customer:
 
            qs = StoreReview.objects.filter(seller=self.seller, customer=self.customer)
 
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
 
            if qs.exists():
                raise ValidationError("You already reviewed this store.")
 
        return cleaned_data
 
 
class SellerReviewCustomerForm(forms.ModelForm):
 
    def __init__(self, *args, seller=None, customer=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.seller = seller
        self.customer = customer
 
        self.fields["rating"].required = False
        self.fields["comment"].required = False
 
    class Meta:
        model = SellerReviewCustomer
 
        fields = [
            "rating",
            "comment",
        ]
 
        widgets = {
 
            "comment": forms.Textarea(
                attrs={
                    "placeholder": "Write your comment...",
                    "rows": 4
                }
            )
 
        }
 
    def clean(self):
        cleaned_data = super().clean()
 
        if self.seller and self.customer:
 
            if self.customer.user == self.seller.user:
                raise ValidationError("You cannot review yourself.")
 
            qs = SellerReviewCustomer.objects.filter(
                seller=self.seller, customer=self.customer
            )
 
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
 
            if qs.exists():
                raise ValidationError("You already reviewed this customer.")
        return cleaned_data
 
 