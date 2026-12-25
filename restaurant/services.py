from django.db import transaction
from rest_framework.exceptions import ValidationError

from .models import CartItem, Order, OrderItem


@transaction.atomic
def add_to_cart(user, menuitem, quantity):
    """Add a menu item, or raise the quantity of the line that is already there."""
    line = CartItem.objects.select_for_update().filter(user=user, menuitem=menuitem).first()
    if line is None:
        line = CartItem(user=user, menuitem=menuitem, quantity=0)
    line.quantity += quantity
    line.unit_price = menuitem.price
    line.price = line.unit_price * line.quantity
    line.save()
    return line


@transaction.atomic
def place_order(user):
    """Turn the user's cart into an order. Either every step succeeds or none does."""
    lines = list(user.cart_items.select_for_update())
    if not lines:
        raise ValidationError({'detail': 'Your cart is empty.'})

    order = Order.objects.create(user=user, total=sum(line.price for line in lines))
    OrderItem.objects.bulk_create(
        OrderItem(
            order=order,
            menuitem_id=line.menuitem_id,
            quantity=line.quantity,
            unit_price=line.unit_price,
            price=line.price,
        )
        for line in lines
    )
    user.cart_items.all().delete()
    return order
