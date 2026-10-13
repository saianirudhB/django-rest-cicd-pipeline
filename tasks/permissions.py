from rest_framework import permissions


class IsOwner(permissions.BasePermission):
    """Object-level permission restricting access to the task's owner."""

    def has_object_permission(self, request, view, obj):
        return obj.owner_id == request.user.id
