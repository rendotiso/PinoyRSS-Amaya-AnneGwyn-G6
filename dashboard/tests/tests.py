from django.test import TestCase
from django.urls import reverse
from accounts.models import CustomUser


class DashboardTests(TestCase):
    def setUp(self):
        self.regular = CustomUser.objects.create_user(
            username='user1', email='user1@example.com', password='StrongPassword123!', role='user'
        )
        self.admin = CustomUser.objects.create_user(
            username='admin1', email='admin1@example.com', password='StrongPassword123!', role='admin', is_staff=True
        )

    def test_dashboard_requires_login_and_hides_admin_link_for_regular_user(self):
        anon = self.client.get(reverse('dashboard'))
        self.assertRedirects(anon, f"{reverse('accounts:login')}?next={reverse('dashboard')}")

        self.client.force_login(self.regular)
        resp = self.client.get(reverse('dashboard'))
        self.assertEqual(resp.status_code, 200)
        self.assertNotContains(resp, reverse('admin_panel'))

    def test_admin_panel_rbac_enforcement(self):
        self.client.force_login(self.regular)
        forbidden = self.client.get(reverse('admin_panel'))
        self.assertEqual(forbidden.status_code, 403)

        self.client.force_login(self.admin)
        allowed = self.client.get(reverse('admin_panel'))
        self.assertEqual(allowed.status_code, 200)
        self.assertContains(allowed, 'Admin panel')