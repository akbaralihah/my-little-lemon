from rest_framework.permissions import SAFE_METHODS, IsAuthenticated

from .roles import Role, can_manage, get_role


class IsManager(IsAuthenticated):
    def has_permission(self, request, view):
        return super().has_permission(request, view) and can_manage(request.user)


class IsManagerOrReadOnly(IsAuthenticated):
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return request.method in SAFE_METHODS or can_manage(request.user)


class IsCustomer(IsAuthenticated):
    def has_permission(self, request, view):
        return super().has_permission(request, view) and get_role(request.user) == Role.CUSTOMER


class OrderDetailPermission(IsAuthenticated):
    """Everyone may read, managers and delivery crew may update, only managers may delete."""

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        if request.method in SAFE_METHODS or can_manage(request.user):
            return True
        return request.method != 'DELETE' and get_role(request.user) == Role.DELIVERY_CREW
