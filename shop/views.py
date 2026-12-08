from django.shortcuts import redirect, render,get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib import messages
from .forms import ratingform, registrationform
from models import product, category, rating, cart,cartItem, order ,orderItem
# Create your views here.

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('')
        else:
            messages.error(request, 'Invalid username or password.')
            
    return render(request, '')        
    
def register_view(request):
    if request.method == 'POST':
        form = registrationform(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Registration successful.')

def logout_view(request):
    logout(request)
    return redirect('')    