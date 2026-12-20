import json
import requests

from django.conf import settings
from django.template.loader import render_to_string
from django.core.mail import EmailMultiAlternatives


def generate_sslcommerz_payment(order, request):
    post_data = {
        'store_id': settings.SSLCOMMERZ_STORE_ID,
        'store_passwd': settings.SSLCOMMERZ_STORE_PASSWORD,
        'total_amount': str(order.get_total_cost()),
        'currency': 'BDT',
        'tran_id': str(order.id),

        'success_url': request.build_absolute_uri('/payment/success/'),
        'fail_url': request.build_absolute_uri('/payment/fail/'),
        'cancel_url': request.build_absolute_uri('/payment/cancel/'),

        'cus_name': f'{order.first_name} {order.last_name}',
        'cus_email': order.email,
        'cus_add1': order.address,
        'cus_city': order.city,
        'cus_postcode': order.postal_code,
        'cus_country': 'Bangladesh',

        'shipping_method': 'NO',
        'product_name': f'Order #{order.id}',
        'product_category': 'E-commerce',
        'product_profile': 'general',
    }
    response = requests.post(settings.SSLCOMMERZ_PAYMENT_URL, data=post_data)
    return json.load(response.text)
        
def send_confirmation_email(order):
    subject = f"order confirmation - order #{order.id}" 
    message = render_to_string('',{'order':order })
    to = order.email
    send_email = EmailMultiAlternatives(subject, '',to=[to])
    send_email.attach_alternative(message,"text/html")
    send_email.send()
    

  
     
        

        