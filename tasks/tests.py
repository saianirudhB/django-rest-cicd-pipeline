from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

from tasks.models import Task

User = get_user_model()


class TaskCRUDTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="janedoe", password="S3cure-Pass!23")
        self.other_user = User.objects.create_user(username="johndoe", password="S3cure-Pass!23")

        self.list_url = reverse("tasks:task-list")
        self.authenticate_as(self.user)

    def authenticate_as(self, user):
        response = self.client.post(
            reverse("accounts:login"),
            {"username": user.username, "password": "S3cure-Pass!23"},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")

    def test_list_requires_authentication(self):
        self.client.credentials()  # clear auth header
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_task(self):
        payload = {"title": "Write CI/CD README", "description": "Document the pipeline", "priority": "HIGH"}
        response = self.client.post(self.list_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Task.objects.count(), 1)
        task = Task.objects.get()
        self.assertEqual(task.owner, self.user)
        self.assertEqual(task.status, Task.Status.TODO)

    def test_create_task_rejects_blank_title(self):
        response = self.client.post(self.list_url, {"title": "   "}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_list_only_returns_own_tasks(self):
        Task.objects.create(owner=self.user, title="Mine")
        Task.objects.create(owner=self.other_user, title="Not mine")

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        titles = [task["title"] for task in response.data["results"]]
        self.assertEqual(titles, ["Mine"])

    def test_retrieve_own_task(self):
        task = Task.objects.create(owner=self.user, title="Mine")
        response = self.client.get(reverse("tasks:task-detail", args=[task.id]))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["title"], "Mine")

    def test_cannot_retrieve_other_users_task(self):
        task = Task.objects.create(owner=self.other_user, title="Not mine")
        response = self.client.get(reverse("tasks:task-detail", args=[task.id]))

        # Filtered out of the queryset entirely -> 404, not 403, so we
        # don't leak the existence of other users' tasks.
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_update_own_task(self):
        task = Task.objects.create(owner=self.user, title="Mine")
        response = self.client.patch(
            reverse("tasks:task-detail", args=[task.id]), {"status": "DONE"}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        task.refresh_from_db()
        self.assertEqual(task.status, "DONE")

    def test_cannot_update_other_users_task(self):
        task = Task.objects.create(owner=self.other_user, title="Not mine")
        response = self.client.patch(
            reverse("tasks:task-detail", args=[task.id]), {"status": "DONE"}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_delete_own_task(self):
        task = Task.objects.create(owner=self.user, title="Mine")
        response = self.client.delete(reverse("tasks:task-detail", args=[task.id]))

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Task.objects.count(), 0)

    def test_filter_by_status(self):
        Task.objects.create(owner=self.user, title="Todo task", status=Task.Status.TODO)
        Task.objects.create(owner=self.user, title="Done task", status=Task.Status.DONE)

        response = self.client.get(self.list_url, {"status": "DONE"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        titles = [task["title"] for task in response.data["results"]]
        self.assertEqual(titles, ["Done task"])
