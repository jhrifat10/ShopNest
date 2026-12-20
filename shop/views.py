from django.conf import settings
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from allauth.socialaccount.models import SocialApp

from .forms import RegistrationForm


def _google_login_enabled():
    return SocialApp.objects.filter(
        provider='google',
        sites__id=settings.SITE_ID,
    ).exists()


def _get_redirect_url(request):
    next_url = request.POST.get('next') or request.GET.get('next')
    if next_url and url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return next_url
    return reverse('shop:home')


def home_view(request):
    return render(request, 'shop/home.html')


def login_view(request):
    form = AuthenticationForm(
        request,
        data=request.POST if request.method == 'POST' else None,
    )
    if request.method == 'POST' and form.is_valid():
        login(request, form.get_user())
        return redirect(_get_redirect_url(request))

    return render(
        request,
        'shop/login.html',
        {
            'form': form,
            'google_provider_enabled': _google_login_enabled(),
        },
    )


def register_view(request):
    form = RegistrationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user, backend=settings.AUTHENTICATION_BACKENDS[0])
        messages.success(request, 'Registration successful.')
        return redirect(_get_redirect_url(request))

    return render(
        request,
        'shop/register.html',
        {
            'form': form,
            'google_provider_enabled': _google_login_enabled(),
        },
    )


@require_POST
def logout_view(request):
    logout(request)
    return redirect('shop:login')