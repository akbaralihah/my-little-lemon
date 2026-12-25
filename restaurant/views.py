from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .filters import BookingFilter, MenuItemFilter
from .models import Booking, Category, MenuItem, Order
from .permissions import IsCustomer, IsManager, IsManagerOrReadOnly, OrderDetailPermission
from .roles import can_manage
from .serializers import (
    AddMemberSerializer,
    BookingSerializer,
    CartItemSerializer,
    CategorySerializer,
    CrewOrderUpdateSerializer,
    ManagerOrderUpdateSerializer,
    MemberSerializer,
    MenuItemSerializer,
    OrderSerializer,
)
from .services import add_to_cart, place_order

User = get_user_model()


class GroupMembersView(APIView):
    permission_classes = [IsManager]
    group_name = None

    def get(self, request):
        members = User.objects.filter(groups__name=self.group_name).order_by('id')
        return Response(MemberSerializer(members, many=True).data)

    def post(self, request):
        serializer = AddMemberSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['username']
        user.groups.add(Group.objects.get(name=self.group_name))
        return Response(MemberSerializer(user).data, status=status.HTTP_201_CREATED)


class GroupMemberView(APIView):
    permission_classes = [IsManager]
    group_name = None

    def delete(self, request, pk):
        user = get_object_or_404(User, pk=pk, groups__name=self.group_name)
        user.groups.remove(Group.objects.get(name=self.group_name))
        return Response(status=status.HTTP_204_NO_CONTENT)


class CategoryListView(generics.ListCreateAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsManagerOrReadOnly]


class MenuItemListView(generics.ListCreateAPIView):
    queryset = MenuItem.objects.select_related('category')
    serializer_class = MenuItemSerializer
    permission_classes = [IsManagerOrReadOnly]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = MenuItemFilter
    search_fields = ['title', 'category__title']
    ordering_fields = ['price', 'title']


class MenuItemDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = MenuItem.objects.select_related('category')
    serializer_class = MenuItemSerializer
    permission_classes = [IsManagerOrReadOnly]

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {'detail': 'This menu item belongs to existing orders and cannot be deleted.'},
                status=status.HTTP_409_CONFLICT,
            )


class CartView(APIView):
    permission_classes = [IsCustomer]

    def get(self, request):
        lines = request.user.cart_items.select_related('menuitem')
        return Response(CartItemSerializer(lines, many=True).data)

    def post(self, request):
        serializer = CartItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        line = add_to_cart(request.user, **serializer.validated_data)
        return Response(CartItemSerializer(line).data, status=status.HTTP_201_CREATED)

    def delete(self, request):
        request.user.cart_items.all().delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class OrderListView(generics.ListAPIView):
    serializer_class = OrderSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsCustomer()]
        return super().get_permissions()

    def get_queryset(self):
        return Order.objects.visible_to(self.request.user).prefetch_related('items__menuitem')

    def post(self, request):
        order = place_order(request.user)
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


class OrderDetailView(generics.RetrieveDestroyAPIView):
    serializer_class = OrderSerializer
    permission_classes = [OrderDetailPermission]

    def get_queryset(self):
        return Order.objects.visible_to(self.request.user).prefetch_related('items__menuitem')

    def patch(self, request, pk):
        order = self.get_object()
        serializer_class = (
            ManagerOrderUpdateSerializer if can_manage(request.user) else CrewOrderUpdateSerializer
        )
        serializer = serializer_class(order, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(OrderSerializer(order).data)

    def put(self, request, pk):
        return self.patch(request, pk)


class BookingListView(generics.ListCreateAPIView):
    queryset = Booking.objects.all()
    serializer_class = BookingSerializer
    permission_classes = [AllowAny]
    pagination_class = None
    filter_backends = [DjangoFilterBackend]
    filterset_class = BookingFilter

    def perform_create(self, serializer):
        try:
            with transaction.atomic():
                serializer.save()
        except IntegrityError:
            # Another guest took the slot after validation.
            raise ValidationError({'non_field_errors': ['This time is already booked.']})
