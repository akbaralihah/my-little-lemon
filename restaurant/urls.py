from django.urls import path

from . import views
from .roles import DELIVERY_CREW_GROUP, MANAGER_GROUP

urlpatterns = [
    path('groups/manager/users', views.GroupMembersView.as_view(group_name=MANAGER_GROUP)),
    path('groups/manager/users/<int:pk>', views.GroupMemberView.as_view(group_name=MANAGER_GROUP)),
    path('groups/delivery-crew/users', views.GroupMembersView.as_view(group_name=DELIVERY_CREW_GROUP)),
    path('groups/delivery-crew/users/<int:pk>', views.GroupMemberView.as_view(group_name=DELIVERY_CREW_GROUP)),
    path('categories', views.CategoryListView.as_view()),
    path('menu-items', views.MenuItemListView.as_view()),
    path('menu-items/<int:pk>', views.MenuItemDetailView.as_view()),
    path('cart/menu-items', views.CartView.as_view()),
    path('bookings', views.BookingListView.as_view(), name='bookings'),
    path('orders', views.OrderListView.as_view()),
    path('orders/<int:pk>', views.OrderDetailView.as_view()),
]
