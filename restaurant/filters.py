import django_filters

from .models import Booking, MenuItem


class MenuItemFilter(django_filters.FilterSet):
    category = django_filters.CharFilter(field_name='category__slug')
    min_price = django_filters.NumberFilter(field_name='price', lookup_expr='gte')
    max_price = django_filters.NumberFilter(field_name='price', lookup_expr='lte')

    class Meta:
        model = MenuItem
        fields = ['category', 'featured', 'min_price', 'max_price']


class BookingFilter(django_filters.FilterSet):
    date = django_filters.DateFilter(field_name='reservation_date')

    class Meta:
        model = Booking
        fields = ['date']
