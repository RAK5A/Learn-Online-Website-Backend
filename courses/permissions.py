from rest_framework.permissions import BasePermission


class IsStudent(BasePermission):
    """Allows access only to logged-in users in the Student group."""

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.groups.filter(name='Student').exists()
        )