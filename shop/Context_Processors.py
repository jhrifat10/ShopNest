
from django.db.models import Sum

from .models import cart as Cart


def cart_items_count(request):

    if not request.user.is_authenticated:
        return {
            'cart_items_count': 0
        }

    total_items = Cart.objects.filter(
        user=request.user
    ).aggregate(
        total=Sum('items__quantity')
    )['total'] or 0

    return {
        'cart_items_count': total_items
    }
