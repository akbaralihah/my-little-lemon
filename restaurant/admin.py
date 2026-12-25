from django.contrib import admin

from .models import Booking, CartItem, Category, MenuItem, Order, OrderItem

admin.site.register([Category, MenuItem, CartItem, Order, OrderItem, Booking])
