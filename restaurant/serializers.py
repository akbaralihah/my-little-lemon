from multiprocessing import resource_tracker

from django.contrib.auth import get_user_model
from django.utils import timezone
from djoser.serializers import TokenCreateSerializer
from rest_framework import serializers
from rest_framework.validators import UniqueTogetherValidator

from .models import Booking, CartItem, Category, MenuItem, Order, OrderItem
from .roles import DELIVERY_CREW_GROUP

User = get_user_model()


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'title', 'slug']


class MenuItemSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    category_id = serializers.PrimaryKeyRelatedField(
        source='category', queryset=Category.objects.all(), write_only=True,
    )

    class Meta:
        model = MenuItem
        fields = ['id', 'title', 'price', 'description', 'featured', 'category', 'category_id']


class MemberSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email']


class AddMemberSerializer(serializers.Serializer):
    username = serializers.SlugRelatedField(
        slug_field='username',
        queryset=User.objects.all(),
    )


class CartItemSerializer(serializers.ModelSerializer):
    menuitem_id = serializers.PrimaryKeyRelatedField(
        source='menuitem',
        queryset=MenuItem.objects.all(),
    )
    title = serializers.CharField(source='menuitem.title', read_only=True)
    quantity = serializers.IntegerField(min_value=1, max_value=100)

    class Meta:
        model = CartItem
        fields = [
            'id',
            'user',
            'menuitem_id',
            'title',
            'quantity',
            'unit_price',
            'price',
        ]
        read_only_fields = ['user', 'unit_price', 'price']


class OrderItemSerializer(serializers.ModelSerializer):
    title = serializers.CharField(source='menuitem.title', read_only=True)

    class Meta:
        model = OrderItem
        fields = ['menuitem_id', 'title', 'quantity', 'unit_price', 'price']


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = ['id', 'user', 'delivery_crew', 'status', 'total', 'date', 'items']


class OrderUpdateSerializer(serializers.ModelSerializer):
    """Rejects fields the role may not change instead of silently ignoring them."""

    def validate(self, attrs):
        forbidden = set(self.initial_data) - set(self.fields)
        if forbidden:
            raise serializers.ValidationError(
                {field: 'You are not allowed to change this field.' for field in
                    sorted(forbidden)},
            )
        if not attrs:
            raise serializers.ValidationError({'detail': 'No changes were submitted.'})
        return attrs


class CrewOrderUpdateSerializer(OrderUpdateSerializer):
    class Meta:
        model = Order
        fields = ['status']


class ManagerOrderUpdateSerializer(OrderUpdateSerializer):
    delivery_crew = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(groups__name=DELIVERY_CREW_GROUP),
        allow_null=True,
        error_messages={'does_not_exist': 'This user is not a delivery crew member.'},
    )

    class Meta:
        model = Order
        fields = ['delivery_crew', 'status']


class BookingSerializer(serializers.ModelSerializer):
    reservation_time = serializers.CharField(source='get_reservation_slot_display', read_only=True)

    class Meta:
        model = Booking
        fields = ['id', 'first_name', 'reservation_date', 'reservation_slot', 'reservation_time']
        validators = [
            UniqueTogetherValidator(
                queryset=Booking.objects.all(),
                fields=['reservation_date', 'reservation_slot'],
                message='This time is already booked.',
            ),
        ]

    def validate_reservation_date(self, value):
        if value < timezone.localdate():
            raise serializers.ValidationError('The reservation date cannot be in the past.')
        return value


class LoginSerializer(TokenCreateSerializer):
    def get_fields(self):
        return {
            'username': serializers.CharField(required=False),
            **super().get_fields()
        }
