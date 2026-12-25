from django.urls import path

from . import pages

urlpatterns = [
    path('', pages.HomePage.as_view(), name='home'),
    path('about/', pages.AboutPage.as_view(), name='about'),
    path('menu/', pages.MenuPage.as_view(), name='menu'),
    path('menu_item/<int:pk>/', pages.MenuItemPage.as_view(), name='menu_item'),
    path('book/', pages.BookPage.as_view(), name='book'),
    path('reservations/', pages.ReservationsPage.as_view(), name='reservations'),
]
