from django import forms

from accounts.models import Seller
from .models import Product, Category


# =========================
# Product Create Form
# =========================
class ProductCreateForm(forms.ModelForm):
    price = forms.DecimalField(
        required=False,
        min_value=0,
        widget=forms.NumberInput(
            attrs={
                "step": "1",
                "placeholder": "0.0",
            }
        ),
    )
    class Meta:

        model = Product
        exclude = [
            "seller",
            "slug",
            "created_at",
            "updated_at",
            "is_hidden",
        ]

    def save(self, commit=True, seller=None):
        product = super().save(commit=False)

        if seller is not None:
            product.seller = seller

        if commit:
            product.save()

        return product


# =========================
# Product Update Form
# =========================
class ProductUpdateForm(forms.ModelForm):
    price = forms.DecimalField(
        required=False,
        min_value=0,
        widget=forms.NumberInput(
            attrs={
                "step": "1",
                "placeholder": "0.0",
            }
        ),
    )
    class Meta:
        model = Product
        fields = [
            "category",
            "name",
            "description",
            "price",
            "quantity",
            "is_hidden",
        ]
    

# =========================
# Product Search Form
# =========================

class ProductSearchForm(forms.Form):

    search = forms.CharField(
        required=False,
        widget=forms.TextInput(
            attrs={
                "placeholder": "Search products...",
                "class": "form-control",
            }
        ),
    )

    category = forms.ModelChoiceField(
        queryset=Category.objects.all(),
        required=False,
        empty_label="All Categories",
        widget=forms.Select(attrs={"class": "form-select"})
    )

    min_price = forms.DecimalField(
        required=False,
        min_value=0,
        widget=forms.NumberInput(
            attrs={
                "step": "1",
                "placeholder": "Min Price",
                "class": "form-control",
            }
        ),
    )

    max_price = forms.DecimalField(
        required=False,
        min_value=0,
        widget=forms.NumberInput(
            attrs={
                "step": "1",
                "placeholder": "Max Price",
                "class": "form-control",
            }
        ),
    )

    SORT_CHOICES = [
        ("price_low", "Price Low → High"),
        ("price_high", "Price High → Low"),
        ("newest", "Newest First"),
    ]

    sort = forms.ChoiceField(
        choices=SORT_CHOICES,
        required=False,
        widget=forms.Select(attrs={"class": "form-select"})
    )

    rating = forms.DecimalField(
        required=False,
        min_value=0,
        max_value=5,
        widget=forms.NumberInput(
            attrs={
                "placeholder": "Rating",
                "class": "form-control",
            }
        ),
    )

    seller = forms.ModelChoiceField(
        queryset=Seller.objects.all(),
        required=False,
        empty_label="All Stores",
        widget=forms.Select(attrs={"class": "form-select"})
    )
