from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User, Seller


class UserRegisterForm(UserCreationForm):

    #Email field is required and must be unique
    email = forms.EmailField(required=True)
    profile_image = forms.ImageField(required=False)
    phone_number = forms.CharField(max_length=20, required=False)

    class Meta:
        model = User
        fields = [
            "username",
            "email",
            "phone_number",
            "password1",
            "password2",
            "profile_image",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field in self.fields:
            self.fields[field].help_text = None


class SellerRegisterForm(forms.ModelForm):

    delivery_free = forms.DecimalField(
        required=False,
        widget=forms.NumberInput(
            attrs={
                "step": "1",
                "placeholder": "0.0",
            }
        ),
    )
    class Meta:
        model = Seller
        fields = ["store_name", "business_type", "store_description", "delivery_free"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field in self.fields:
            self.fields[field].help_text = None


class EditProfileForm(forms.ModelForm):

    profile_image = forms.ImageField( required=False )
    phone_number = forms.CharField(max_length=20, required=False)
    

    class Meta:
        model = User
        fields = ["username", "phone_number", "profile_image"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field in self.fields:
            self.fields[field].help_text = None


class EditSellerForm(forms.ModelForm):
    delivery_free = forms.DecimalField(
            required=False,
            widget=forms.NumberInput(
                attrs={
                    "step": "1",
                    "placeholder": "0.0",
                }
            ),
        )
    class Meta:
        model = Seller
        fields = ["store_name", "business_type", "store_description", "delivery_free"]


    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field in self.fields:
            self.fields[field].help_text = None



class ContactForm(forms.Form):
    name = forms.CharField(max_length=100)
    email = forms.EmailField()
    subject = forms.CharField(max_length=200)
    message = forms.CharField(widget=forms.Textarea)