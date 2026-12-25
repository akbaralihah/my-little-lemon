from enum import StrEnum

MANAGER_GROUP = 'Manager'
DELIVERY_CREW_GROUP = 'Delivery Crew'


class Role(StrEnum):
    ADMIN = 'admin'
    MANAGER = 'manager'
    DELIVERY_CREW = 'delivery_crew'
    CUSTOMER = 'customer'


def get_role(user):
    """Admins come from Django's staff flags, staff roles from groups, everyone else is a customer."""
    if user.is_staff or user.is_superuser:
        return Role.ADMIN
    groups = set(user.groups.values_list('name', flat=True))
    if MANAGER_GROUP in groups:
        return Role.MANAGER
    if DELIVERY_CREW_GROUP in groups:
        return Role.DELIVERY_CREW
    return Role.CUSTOMER


def can_manage(user):
    return get_role(user) in (Role.ADMIN, Role.MANAGER)
