"""HTML pages of the website. The REST API lives in views.py."""
from django.utils import timezone
from django.views.generic import DetailView, ListView, TemplateView

from .models import Booking, MenuItem


class HomePage(TemplateView):
    template_name = 'restaurant/index.html'


class AboutPage(TemplateView):
    template_name = 'restaurant/about.html'


class MenuPage(ListView):
    model = MenuItem
    template_name = 'restaurant/menu.html'
    context_object_name = 'menu_items'


class MenuItemPage(DetailView):
    model = MenuItem
    template_name = 'restaurant/menu_item.html'
    context_object_name = 'menu_item'


class BookPage(TemplateView):
    template_name = 'restaurant/book.html'

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            today=timezone.localdate(), slots=Booking.Slot.choices, **kwargs,
        )


class ReservationsPage(ListView):
    model = Booking
    template_name = 'restaurant/reservations.html'
    context_object_name = 'bookings'
