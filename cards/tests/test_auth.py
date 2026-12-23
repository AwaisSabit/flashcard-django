from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class AuthTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("ayesha", password="strong-pass-123")

    def test_dashboard_redirects_anonymous_to_login(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

    def test_register_creates_account_and_logs_in(self):
        response = self.client.post(reverse("register"), {
            "username": "bilal", "email": "bilal@example.com",
            "password1": "another-strong-456", "password2": "another-strong-456"})
        self.assertRedirects(response, reverse("dashboard"))
        self.assertTrue(User.objects.filter(username="bilal").exists())

    def test_register_rejects_mismatched_passwords(self):
        response = self.client.post(reverse("register"), {
            "username": "bilal", "password1": "another-strong-456", "password2": "different-456"})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="bilal").exists())

    def test_login_with_correct_password(self):
        response = self.client.post(reverse("login"),
                                    {"username": "ayesha", "password": "strong-pass-123"})
        self.assertRedirects(response, reverse("dashboard"))

    def test_login_with_wrong_password_fails(self):
        response = self.client.post(reverse("login"),
                                    {"username": "ayesha", "password": "wrong-pass"})
        self.assertEqual(response.status_code, 200)

    def test_logout_ends_session(self):
        self.client.force_login(self.user)
        self.client.post(reverse("logout"))
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 302)

    def test_login_page_renders(self):
        self.assertContains(self.client.get(reverse("login")), "Log in")

    def test_review_and_progress_require_login(self):
        for name in ["review", "progress", "deck_list", "search"]:
            self.assertEqual(self.client.get(reverse(name)).status_code, 302, name)
