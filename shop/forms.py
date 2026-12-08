form django import forms
form dango.contrib.auth.models import User
form django.core.exceptions import usercreationform
form .moedels import rating,order 

class ratingform(usercreationform):
    email = forms.emailfield(required=True)
    first_name = forms.charfield(max_length=30, required=True)
    last_name = forms.charfield(max_length=30, required=True,)

    class meta:
        model = User
        fields = ('username', 'email', 'first_name', 'last_name', 'password1', 'password2')

class checkoutform(forms.ModelForm):
    class meta:
        model = order
        fields = ['first_name', 'last_name', 'email', 'address', 'city', 'state', 'zip_code', 'country']
        widgets = {
            'note': forms.Textarea(attrs={'rows': 3}),
        }