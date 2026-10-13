from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


class RegisterTests(APITestCase):
    def setUp(self):
        self.url = reverse("accounts:register")
        self.valid_payload = {
            "username": "janedoe",
            "email": "jane@example.com",
            "password": "S3cure-Pass!23",
            "password_confirm": "S3cure-Pass!23",
        }

    def test_register_creates_user(self):
        response = self.client.post(self.url, self.valid_payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(username="janedoe").exists())
        user = User.objects.get(username="janedoe")
        # Password must be hashed, never stored or returned in plain text.
        self.assertNotEqual(user.password, self.valid_payload["password"])
        self.assertNotIn("password", response.data)

    def test_register_rejects_mismatched_passwords(self):
        payload = {**self.valid_payload, "password_confirm": "something-else"}
        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(User.objects.filter(username="janedoe").exists())

    def test_register_rejects_duplicate_email(self):
        User.objects.create_user(username="existing", email="jane@example.com", password="whatever-123")
        response = self.client.post(self.url, self.valid_payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_rejects_weak_password(self):
        payload = {**self.valid_payload, "password": "12345678", "password_confirm": "12345678"}
        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class LoginTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="janedoe", password="S3cure-Pass!23")
        self.login_url = reverse("accounts:login")
        self.refresh_url = reverse("accounts:refresh")
        self.me_url = reverse("accounts:me")

    def test_login_returns_access_and_refresh_tokens(self):
        response = self.client.post(
            self.login_url, {"username": "janedoe", "password": "S3cure-Pass!23"}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

    def test_login_rejects_wrong_password(self):
        response = self.client.post(
            self.login_url, {"username": "janedoe", "password": "wrong"}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_returns_new_access_token(self):
        login_response = self.client.post(
            self.login_url, {"username": "janedoe", "password": "S3cure-Pass!23"}, format="json"
        )
        refresh_token = login_response.data["refresh"]

        response = self.client.post(self.refresh_url, {"refresh": refresh_token}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)

    def test_me_requires_authentication(self):
        response = self.client.get(self.me_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_me_returns_current_user_when_authenticated(self):
        login_response = self.client.post(
            self.login_url, {"username": "janedoe", "password": "S3cure-Pass!23"}, format="json"
        )
        access_token = login_response.data["access"]

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token}")
        response = self.client.get(self.me_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["username"], "janedoe")
