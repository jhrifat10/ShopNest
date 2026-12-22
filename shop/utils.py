
import uuid
import requests

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string


def generate_sslcommerz_payment(order, request):
    if not settings.SSLCOMMERZ_STORE_ID or not settings.SSLCOMMERZ_STORE_PASSWORD:
        raise ValueError('SSLCommerz credentials are not configured.')

    transaction_id = f'ORDER-{order.id}-{uuid.uuid4().hex[:12]}'

    post_data = {
        'store_id': settings.SSLCOMMERZ_STORE_ID,
        'store_passwd': settings.SSLCOMMERZ_STORE_PASSWORD,
        'total_amount': str(order.get_total_cost()),
        'currency': 'BDT',
        'tran_id': transaction_id,

        'success_url': request.build_absolute_uri(
            f'/payment/success/?order_id={order.id}'
        ),
        'fail_url': request.build_absolute_uri(
            f'/payment/fail/{order.id}/'
        ),
        'cancel_url': request.build_absolute_uri(
            f'/payment/cancel/{order.id}/'
        ),

        'cus_name': f'{order.first_name} {order.last_name}',
        'cus_email': order.email,
        'cus_phone': order.phone,
        'cus_add1': order.address,
        'cus_city': order.city,
        'cus_postcode': order.postal_code,
        'cus_country': 'Bangladesh',

        'shipping_method': 'NO',
        'product_name': f'Order #{order.id}',
        'product_category': 'E-commerce',
        'product_profile': 'general',

        'value_a': str(order.id),
    }

    response = requests.post(
        settings.SSLCOMMERZ_API_URL,
        data=post_data,
        timeout=30
    )
    response.raise_for_status()

    result = response.json()

    if result.get('status') != 'SUCCESS' or not result.get('GatewayPageURL'):
        raise ValueError(
            result.get('failedreason', 'Unable to initialize payment.')
        )

    order.transaction_id = transaction_id
    order.save(update_fields=['transaction_id'])

    return result


def validate_sslcommerz_payment(validation_id):
    if not validation_id:
        return None

    params = {
        'val_id': validation_id,
        'store_id': settings.SSLCOMMERZ_STORE_ID,
        'store_passwd': settings.SSLCOMMERZ_STORE_PASSWORD,
        'format': 'json',
    }

    response = requests.get(
        settings.SSLCOMMERZ_VALIDATION_URL,
        params=params,
        timeout=30
    )
    response.raise_for_status()

    return response.json()


def send_confirmation_email(order):
    subject = f'Order Confirmation - Order #{order.id}'

    message = render_to_string(
        'shop/email/order/order_confirmation.html',
        {'order': order}
    )

    email = EmailMultiAlternatives(
        subject=subject,
        body=f'Thank you for your order #{order.id}.',
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[order.email],
    )

    email.attach_alternative(message, 'text/html')
    email.send()


