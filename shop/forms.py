
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import order, rating


class RegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = (
            'username',
            'email',
            'first_name',
            'last_name',
            'password1',
            'password2',
        )


class CheckoutForm(forms.ModelForm):
    class Meta:
        model = order
        fields = (
            'first_name',
            'last_name',
            'email',
            'address',
            'postal_code',
            'city',
            'note',
        )
        widgets = {
            'note': forms.Textarea(attrs={'rows': 3}),
        }


class RatingForm(forms.ModelForm):
    class Meta:
        model = rating
        fields = ('rating', 'comment')
        widgets = {
            'rating': forms.Select(
                choices=[
                    (1, '1 Star'),
                    (2, '2 Stars'),
                    (3, '3 Stars'),
                    (4, '4 Stars'),
                    (5, '5 Stars'),
                ],
                attrs={'class': 'form-control'}
            ),
            'comment': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Write your review...',
            }),
        }
