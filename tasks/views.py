from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import permissions, viewsets

from tasks.models import Task
from tasks.permissions import IsOwner
from tasks.serializers import TaskSerializer


class TaskViewSet(viewsets.ModelViewSet):
    """
    Full CRUD for the authenticated user's tasks.

    * list/retrieve/create/update/partial_update/destroy are all scoped
      to the requesting user -- nobody can see or modify another user's
      tasks (enforced both by the queryset and by the IsOwner object
      permission, belt-and-braces).
    * Supports filtering via query params, e.g. ?status=DONE&priority=HIGH
    """

    serializer_class = TaskSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwner]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["status", "priority"]

    def get_queryset(self):
        return Task.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)
