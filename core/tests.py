from django.test import TestCase
from django.urls import reverse


class HealthCheckTests(TestCase):
    def test_healthz_returns_200_and_ok_status(self):
        response = self.client.get(reverse("core:healthz"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

    def test_healthz_does_not_require_authentication(self):
        # Simply reaching a 200 without credentials proves this -- no
        # assertion on auth headers needed.
        response = self.client.get(reverse("core:healthz"))
        self.assertEqual(response.status_code, 200)
