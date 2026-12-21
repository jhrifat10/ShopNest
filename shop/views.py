

from django.conf import settings
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages
from django.contrib.auth.decorators import login_required

from django.db.models import Q, Min, Max, Avg
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from allauth.socialaccount.models import SocialApp

from .models import (
    category as Category,
    product as Product,
    rating as Rating,
    cart as Cart,
    cartItem as CartItem,
    order as Order,
    orderItem as OrderItem,
)

from .forms import CheckoutForm, RegistrationForm, RatingForm
from .utils import generate_sslcommerz_payment, send_confirmation_email
from django.views.decorators.csrf import csrf_exempt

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


def home_view(request):
    featured_products = Product.objects.filter(available=True).order_by('-created_at')[:8]
    categories = Category.objects.all()
    return render(request, '', {'featured_products': featured_products, 'categories': categories})

def product_list(request, category_slug=None):
    category = None
    categories = Category.objects.all()
    products = Product.objects.filter(available=True)

    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=category)

    min_price =products.aggregate(Min('price'))['price__min']
    max_price =products.aggregate(Max('price'))['price__max']

    if request.GET.get('min_price'):
        products = products.filter(price__gte=request.GET.get('min_price'))

    if request.GET.get('max_price'):
        products = products.filter(price__lte=request.GET.get('max_price'))    

    if request.GET.get('rating'):
        min_rating = request.GET.get('rating')
        products = products.annotate(avg_rating=Avg('ratings__rating')).filter(avg_rating__gte=min_rating)
    if request.GET.get('search'):
        query = request.GET.get('search')
        products = products.filter(
            Q(name__icontains=query) | 
            Q(description__icontains=query)|
            Q(category__icontains=query))
    return render(request, 'shop',
        {'category': category,
        'categories': categories,
        'products': products,
        'min_price': min_price,
        'max_price': max_price} )

def product_detail(request, id, slug):
    product = get_object_or_404(Product, id=id, slug=slug, available=True)
    related_products = Product.objects.filter(category=product.category).exclude(id=product.id)
    user_rating = None
    if request.user.is_authenticated:
        try:
            user_rating = Rating.objects.get(user=request.user, product=product)
        except Rating.DoesNotExist:
            pass

    rating_form = RatingForm(instance=user_rating)
    return render(request, '',{
        'product': product, 
        'related_products': related_products, 
        'user_rating': user_rating, 
        'rating_form': rating_form})
@login_required
def cart_detail(request):
    try:
        cart = Cart.objects.get(user=request.user)
    except Cart.DoesNotExist:
        cart = Cart.objects.create(user=request.user)
    return render(request, '', {'cart': cart})

@login_required
def cart_add(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    try:
        cart = Cart.objects.get(user=request.user)
    except Cart.DoesNotExist:
        cart = Cart.objects.create(user=request.user)
    try:
        cart_item = CartItem.objects.get(cart=cart, product=product)
        cart_item.quantity += 1
        cart_item.save()
    except CartItem.DoesNotExist:
        CartItem.objects.create(cart=cart, product=product, quantity=1) 
           
    messages.success(request, f'Added {product.name} Has been added to your cart.')
    return redirect('')
@login_required
def cart_remove(request, product_id):
    cart = get_object_or_404(Cart, user=request.user)
    product = get_object_or_404(Product, id=product_id)
    cart_item = get_object_or_404(CartItem, cart=cart, product=product)
    cart_item.delete()
    messages.success(request, f'Removed {product.name} from your cart.')
    return redirect('')
@login_required
def cart_update(request, product_id):
    cart = get_object_or_404(Cart, user=request.user)
    product = get_object_or_404(Product, id=product_id)
    cart_item = get_object_or_404(CartItem, cart=cart, product=product)

    quantity = int(request.POST.get('quantity', 1))
    if quantity <= 0:
        cart_item.delete()
        messages.success(request, f'Removed {product.name} from your cart.')
    else:
        cart.quantity = quantity
        cart_item.save()
        messages.success(request, f' cart Updated Successfully.') 
    return redirect('')     

@login_required
def checkout(request):
    try:
        cart = Cart.objects.get(user=request.user)
        if not cart.items.exists():
            messages.error(request, 'Your cart is empty.')
            return redirect('')
    except cart.DoesNotExist:
        messages.error(request, 'Your cart is empty.')
        return redirect('')
    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            order = form.save(commit=False)
            order.user = request.user
            order.save()
            for item in cart.items.all():
                order.items.create(
                    order=order,
                    product=item.product,
                    quantity=item.quantity,
                    price=item.product.price
                )
            cart.items.all().delete()
            request.session['order_id'] = order.id
            return redirect('') 
        else:
            initial_data = {}
            if request.first_name:
                initial_data['first_name'] = request.user.first_name
            if request.last_name:
                initial_data['last_name'] = request.user.last_name
            if request.email:
                initial_data['email'] = request.user.email
            form = CheckoutForm(initial=initial_data)
    return render(request, '', {'form': form, 'cart': cart})


@login_required
def payment_process(request):
    order_id = request.session.get('order_id')
    if not order_id:
        return redirect('')

    order = get_object_or_404(Order, id=order_id, user=request.user)
    payment_data = generate_sslcommerz_payment(order, request)
    if payment_data.get('status') == 'SUCCESS':
        return redirect(payment_data.get('GatewayPageURL'))
    else:
        messages.error(request, 'Payment Gateway Error. Please try again.')
        return redirect('')
            
@csrf_exempt
@login_required
def payment_success(request):
    order= get_object_or_404(Order, id=request.session.get('order_id'), user=request.user)
    order.paid = True
    order.status = 'processing'
    order.transaction_id = order.transaction_id
    order.save()

    order_items = order.items.all()
    for item in order_items:
        product = item.product
        product.stock -= item.quantity
        product.save()

        if product.stock < 0:
            product.stock = 0
        product.save()

    send_order_confirmation_email(order)
    messages.success(request,"payment successfull")

@csrf_exempt
@login_required
def payment_fail(request, order_id):
    Order = get_object_or_404(Order,id=order_id,user=request.user)
    order.status ='canceled'
    order.save()
    return redirect('')

@csrf_exempt
@login_required
def payment_cancel(request, order_id):
    Order = get_object_or_404(Order,id=order_id,user=request.user)
    order.status ='canceled'
    order.save()
    return redirect('')

@login_required 
def payment_

