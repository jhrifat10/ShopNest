
from decimal import Decimal, InvalidOperation
import math
import logging

import requests

from django.conf import settings
from django.contrib.auth import login, logout, authenticate
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q, Min, Max, Avg
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt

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
from .utils import (
    generate_sslcommerz_payment,
    validate_sslcommerz_payment,
    send_confirmation_email,
)


logger = logging.getLogger(__name__)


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
    featured_products = Product.objects.filter(
        available=True
    ).order_by('-created')[:8]

    categories = Category.objects.all()

    return render(request, 'shop/home.html', {
        'featured_products': featured_products,
        'categories': categories,
    })


def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(
            request,
            username=username,
            password=password,
        )

        if user is not None:
            login(request, user)
            return redirect(_get_redirect_url(request))

        messages.error(request, 'Invalid username or password')

    return render(request, 'shop/login.html', {
        'google_provider_enabled': _google_login_enabled(),
    })


def register_view(request):
    form = RegistrationForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        user = form.save()

        login(
            request,
            user,
            backend=settings.AUTHENTICATION_BACKENDS[0],
        )

        messages.success(request, 'Registration successful.')
        return redirect('shop:profile')

    return render(request, 'shop/register.html', {
        'form': form,
        'google_provider_enabled': _google_login_enabled(),
    })


@require_POST
def logout_view(request):
    logout(request)
    return redirect('shop:login')


def product_list(request, category_slug=None):
    category = None
    categories = Category.objects.all()

    products = Product.objects.filter(available=True)

    if category_slug:
        category = get_object_or_404(
            Category,
            slug=category_slug,
        )
        products = products.filter(category=category)

    price_range = products.aggregate(
        min_price=Min('price'),
        max_price=Max('price'),
    )

    min_price = price_range['min_price']
    max_price = price_range['max_price']

    selected_min_price = request.GET.get('min_price', '')
    selected_max_price = request.GET.get('max_price', '')

    if selected_min_price:
        try:
            min_value = Decimal(selected_min_price)

            if min_value.is_finite() and min_value >= 0:
                products = products.filter(price__gte=min_value)
            else:
                selected_min_price = ''

        except (InvalidOperation, ValueError, TypeError):
            selected_min_price = ''

    if selected_max_price:
        try:
            max_value = Decimal(selected_max_price)

            if max_value.is_finite() and max_value >= 0:
                products = products.filter(price__lte=max_value)
            else:
                selected_max_price = ''

        except (InvalidOperation, ValueError, TypeError):
            selected_max_price = ''

    selected_rating = request.GET.get('rating', '')

    if selected_rating:
        try:
            min_rating = float(selected_rating)

            if math.isfinite(min_rating) and 0 <= min_rating <= 5:
                products = products.annotate(
                    avg_rating=Avg('ratings__rating')
                ).filter(avg_rating__gte=min_rating)
            else:
                selected_rating = ''

        except (ValueError, TypeError):
            selected_rating = ''

    query = request.GET.get('search', '').strip()

    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query)
        )

    products = products.order_by('-created')

    paginator = Paginator(products, 12)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'shop/product_list.html', {
        'category': category,
        'categories': categories,
        'products': page_obj,
        'page_obj': page_obj,
        'paginator': paginator,
        'min_price': min_price,
        'max_price': max_price,
        'selected_min_price': selected_min_price,
        'selected_max_price': selected_max_price,
        'selected_rating': selected_rating,
        'search_query': query,
    })


def product_detail(request, id, slug):
    product = get_object_or_404(
        Product,
        id=id,
        slug=slug,
        available=True,
    )

    related_products = Product.objects.filter(
        category=product.category,
        available=True,
    ).exclude(id=product.id).order_by('-created')[:4]

    user_rating = None

    if request.user.is_authenticated:
        user_rating = Rating.objects.filter(
            user=request.user,
            product=product,
        ).first()

    rating_form = RatingForm(instance=user_rating)

    return render(request, 'shop/product_detail.html', {
        'product': product,
        'related_products': related_products,
        'user_rating': user_rating,
        'rating_form': rating_form,
    })


@login_required
def cart_detail(request):
    cart, created = Cart.objects.get_or_create(
        user=request.user
    )

    return render(request, 'shop/cart.html', {
        'cart': cart,
    })


@login_required
@require_POST
def cart_add(request, product_id):
    product = get_object_or_404(
        Product,
        id=product_id,
        available=True,
    )

    if product.stock <= 0:
        messages.warning(
            request,
            'Sorry, this product is out of stock.'
        )
        return redirect(
            'shop:product_detail',
            id=product.id,
            slug=product.slug,
        )

    cart, created = Cart.objects.get_or_create(
        user=request.user
    )

    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        defaults={'quantity': 1},
    )

    if not created:
        if cart_item.quantity < product.stock:
            cart_item.quantity += 1
            cart_item.save(update_fields=['quantity'])
        else:
            messages.warning(
                request,
                'Maximum available stock reached.'
            )
            return redirect('shop:cart_details')

    messages.success(
        request,
        f'{product.name} has been added to your cart.'
    )

    return redirect('shop:cart_details')


@login_required
@require_POST
def cart_remove(request, product_id):
    cart = get_object_or_404(
        Cart,
        user=request.user,
    )

    product = get_object_or_404(
        Product,
        id=product_id,
    )

    cart_item = get_object_or_404(
        CartItem,
        cart=cart,
        product=product,
    )

    cart_item.delete()

    messages.success(
        request,
        f'Removed {product.name} from your cart.'
    )

    return redirect('shop:cart_details')


@login_required
@require_POST
def cart_update(request, product_id):
    cart = get_object_or_404(
        Cart,
        user=request.user,
    )

    product = get_object_or_404(
        Product,
        id=product_id,
    )

    cart_item = get_object_or_404(
        CartItem,
        cart=cart,
        product=product,
    )

    try:
        quantity = int(request.POST.get('quantity', 1))
    except (ValueError, TypeError):
        messages.error(request, 'Invalid quantity.')
        return redirect('shop:cart_details')

    if quantity <= 0:
        cart_item.delete()
        messages.success(
            request,
            f'Removed {product.name} from your cart.'
        )

    elif quantity > product.stock:
        messages.error(
            request,
            f'Only {product.stock} items are available.'
        )

    else:
        cart_item.quantity = quantity
        cart_item.save(update_fields=['quantity'])
        messages.success(
            request,
            'Cart updated successfully.'
        )

    return redirect('shop:cart_details')


@login_required
def checkout(request):
    cart = Cart.objects.filter(
        user=request.user
    ).first()

    if not cart or not cart.items.exists():
        messages.error(request, 'Your cart is empty.')
        return redirect('shop:cart_details')

    initial_data = {
        'first_name': request.user.first_name,
        'last_name': request.user.last_name,
        'email': request.user.email,
    }

    if request.method == 'POST':
        form = CheckoutForm(request.POST)

        if form.is_valid():
            cart_items = list(
                cart.items.select_related('product')
            )

            for item in cart_items:
                if (
                    not item.product.available
                    or item.quantity > item.product.stock
                ):
                    messages.error(
                        request,
                        f'{item.product.name} does not have enough stock.'
                    )
                    return redirect('shop:cart_details')

            with transaction.atomic():
                new_order = form.save(commit=False)
                new_order.user = request.user
                new_order.save()

                for item in cart_items:
                    OrderItem.objects.create(
                        order=new_order,
                        product=item.product,
                        quantity=item.quantity,
                        price=item.product.price,
                    )

            request.session['order_id'] = new_order.id

            return redirect('shop:payment_process')

    else:
        form = CheckoutForm(initial=initial_data)

    return render(request, 'shop/checkout.html', {
        'form': form,
        'cart': cart,
    })


@login_required
def payment_process(request):
    order_id = request.session.get('order_id')

    if not order_id:
        messages.error(request, 'No order found.')
        return redirect('shop:home')

    order = get_object_or_404(
        Order,
        id=order_id,
        user=request.user,
    )

    if order.paid:
        return redirect('shop:profile')

    try:
        payment_data = generate_sslcommerz_payment(
            order,
            request,
        )

        return redirect(payment_data['GatewayPageURL'])

    except (requests.RequestException, ValueError, KeyError) as error:
        logger.exception('SSLCommerz payment initialization failed: %s', error)
        messages.error(
            request,
            'Payment gateway error. Please try again.'
        )
        return redirect('shop:checkout')


def _get_callback_order(request, order_id=None):
    callback_order_id = (
        order_id
        or request.POST.get('value_a')
        or request.GET.get('order_id')
    )

    transaction_id = (
        request.POST.get('tran_id')
        or request.GET.get('tran_id')
    )

    if not callback_order_id or not transaction_id:
        return None

    try:
        callback_order = Order.objects.get(
            id=callback_order_id,
            transaction_id=transaction_id,
        )
    except (Order.DoesNotExist, ValueError, TypeError):
        return None

    return callback_order


@csrf_exempt
@require_POST
def payment_success(request):
    order = _get_callback_order(request)

    if not order:
        messages.error(request, 'Invalid payment information.')
        return redirect('shop:home')

    if order.paid:
        return redirect('shop:profile')

    validation_id = request.POST.get('val_id')

    if not validation_id:
        messages.error(request, 'Payment validation failed.')
        return redirect('shop:home')

    try:
        validation_data = validate_sslcommerz_payment(validation_id)
    except (requests.RequestException, ValueError) as error:
        logger.exception('SSLCommerz validation failed: %s', error)
        messages.error(request, 'Unable to verify payment.')
        return redirect('shop:home')

    if not validation_data:
        messages.error(request, 'Payment validation failed.')
        return redirect('shop:home')

    if validation_data.get('status') not in ('VALID', 'VALIDATED'):
        messages.error(request, 'Payment was not successful.')
        return redirect('shop:home')

    if validation_data.get('tran_id') != order.transaction_id:
        messages.error(request, 'Transaction ID mismatch.')
        return redirect('shop:home')

    try:
        paid_amount = Decimal(str(validation_data.get('amount')))
    except (InvalidOperation, TypeError, ValueError):
        messages.error(request, 'Invalid payment amount.')
        return redirect('shop:home')

    if (
        paid_amount != order.get_total_cost()
        or validation_data.get('currency') != 'BDT'
    ):
        messages.error(request, 'Payment amount or currency mismatch.')
        return redirect('shop:home')

    email_order = None

    with transaction.atomic():
        locked_order = Order.objects.select_for_update().get(
            id=order.id
        )

        if not locked_order.paid:
            locked_items = list(
                locked_order.items.select_related('product')
            )

            for item in locked_items:
                product = Product.objects.select_for_update().get(
                    id=item.product_id
                )

                if product.stock < item.quantity:
                    messages.error(
                        request,
                        f'Insufficient stock for {product.name}. Please contact support.'
                    )
                    return redirect('shop:home')

                product.stock -= item.quantity
                product.save(update_fields=['stock'])

            locked_order.paid = True
            locked_order.status = 'processing'
            locked_order.validation_id = validation_id
            locked_order.save(update_fields=[
                'paid',
                'status',
                'validation_id',
                'updated',
            ])

            Cart.objects.filter(
                user=locked_order.user
            ).delete()

            email_order = locked_order

    if email_order:
        try:
            send_confirmation_email(email_order)
        except Exception:
            logger.exception(
                'Order confirmation email failed for order %s',
                email_order.id
            )

    if request.user.is_authenticated and request.user.id == order.user_id:
        messages.success(request, 'Payment successful!')
        return redirect('shop:profile')

    return redirect('shop:login')


@csrf_exempt
def payment_fail(request, order_id):
    order = _get_callback_order(request, order_id)

    if order and not order.paid:
        order.status = 'cancelled'
        order.save(update_fields=['status', 'updated'])

    messages.error(request, 'Payment failed.')
    return redirect('shop:checkout' if request.user.is_authenticated else 'shop:login')


@csrf_exempt
def payment_cancel(request, order_id):
    order = _get_callback_order(request, order_id)

    if order and not order.paid:
        order.status = 'cancelled'
        order.save(update_fields=['status', 'updated'])

    messages.warning(request, 'Payment cancelled.')
    return redirect('shop:cart_details' if request.user.is_authenticated else 'shop:login')


@login_required
def profile(request):
    tab = request.GET.get('tab')

    orders = Order.objects.filter(
        user=request.user
    ).prefetch_related(
        'items__product'
    ).order_by('-created')

    completed_orders = orders.filter(
        status='delivered'
    )

    total_spent = sum(
        order.get_total_cost()
        for order in orders
        if order.paid
    )

    order_history_active = tab == 'orders'

    return render(request, 'shop/profile.html', {
        'user': request.user,
        'orders': orders,
        'order_history_active': order_history_active,
        'completed_orders': completed_orders,
        'total_spent': total_spent,
    })


@login_required
def rate_product(request, product_id):
    product = get_object_or_404(
        Product,
        id=product_id,
    )

    has_purchased = OrderItem.objects.filter(
        order__user=request.user,
        order__paid=True,
        product=product,
    ).exists()

    if not has_purchased:
        messages.warning(
            request,
            'You must buy this product to rate it.'
        )
        return redirect(
            'shop:product_detail',
            id=product.id,
            slug=product.slug,
        )

    rating = Rating.objects.filter(
        user=request.user,
        product=product,
    ).first()

    if request.method == 'POST':
        form = RatingForm(
            request.POST,
            instance=rating,
        )

        if form.is_valid():
            new_rating = form.save(commit=False)
            new_rating.user = request.user
            new_rating.product = product
            new_rating.save()

            messages.success(
                request,
                'Your rating has been submitted.'
            )

            return redirect(
                'shop:product_detail',
                id=product.id,
                slug=product.slug,
            )

    else:
        form = RatingForm(instance=rating)

    return render(request, 'shop/rate_product.html', {
        'product': product,
        'form': form,
    })
