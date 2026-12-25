from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from .roles import Role, get_role


class Category(models.Model):
    title = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)

    class Meta:
        ordering = ['title']
        verbose_name_plural = 'categories'

    def __str__(self):
        return self.title


class MenuItem(models.Model):
    title = models.CharField(max_length=200, unique=True)
    price = models.DecimalField(
        max_digits=6, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))]
    )
    description = models.TextField(max_length=1000, blank=True, default='')
    image = models.CharField(
        max_length=200, blank=True, default='',
        help_text='Path of a static file, for example restaurant/img/grill.jpg',
    )
    featured = models.BooleanField(default=False)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='menu_items')

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.title


class CartItem(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='cart_items')
    menuitem = models.ForeignKey(MenuItem, on_delete=models.CASCADE)
    quantity = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    unit_price = models.DecimalField(max_digits=6, decimal_places=2)
    price = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        ordering = ['id']
        constraints = [
            models.UniqueConstraint(fields=['user', 'menuitem'], name='one_cart_line_per_menu_item'),
        ]


class OrderQuerySet(models.QuerySet):
    def visible_to(self, user):
        role = get_role(user)
        if role in (Role.ADMIN, Role.MANAGER):
            return self
        if role == Role.DELIVERY_CREW:
            return self.filter(delivery_crew=user)
        return self.filter(user=user)


class Order(models.Model):
    class Status(models.IntegerChoices):
        PENDING = 0, 'Pending or out for delivery'
        DELIVERED = 1, 'Delivered'

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='orders')
    delivery_crew = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='deliveries',
    )
    status = models.PositiveSmallIntegerField(choices=Status, default=Status.PENDING)
    total = models.DecimalField(max_digits=10, decimal_places=2)
    date = models.DateField(auto_now_add=True)

    objects = OrderQuerySet.as_manager()

    class Meta:
        ordering = ['-id']


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    menuitem = models.ForeignKey(MenuItem, on_delete=models.PROTECT)
    quantity = models.PositiveSmallIntegerField()
    unit_price = models.DecimalField(max_digits=6, decimal_places=2)
    price = models.DecimalField(max_digits=10, decimal_places=2)


class Booking(models.Model):
    class Slot(models.IntegerChoices):
        TEN = 10, '10 AM'
        ELEVEN = 11, '11 AM'
        TWELVE = 12, '12 PM'
        THIRTEEN = 13, '1 PM'
        FOURTEEN = 14, '2 PM'
        FIFTEEN = 15, '3 PM'
        SIXTEEN = 16, '4 PM'
        SEVENTEEN = 17, '5 PM'
        EIGHTEEN = 18, '6 PM'
        NINETEEN = 19, '7 PM'

    first_name = models.CharField(max_length=200)
    reservation_date = models.DateField()
    reservation_slot = models.PositiveSmallIntegerField(choices=Slot)

    class Meta:
        ordering = ['reservation_date', 'reservation_slot']
        constraints = [
            models.UniqueConstraint(
                fields=['reservation_date', 'reservation_slot'], name='one_booking_per_slot',
            ),
        ]

    def __str__(self):
        return f'{self.first_name}, {self.reservation_date} {self.get_reservation_slot_display()}'
