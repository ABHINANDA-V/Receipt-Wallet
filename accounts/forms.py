
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm


class ReceiptUserCreationForm(UserCreationForm):

    username = forms.EmailField(
        label="Email Address"
    )

    first_name = forms.CharField(
        label="Full Name",
        max_length=150
    )

    class Meta(UserCreationForm.Meta):

        model = User

        fields = (
            "first_name",
            "username",
        )

    def save(self, commit=True):

        user = super().save(commit=False)

        user.email = user.username

        if commit:
            user.save()

        return user
