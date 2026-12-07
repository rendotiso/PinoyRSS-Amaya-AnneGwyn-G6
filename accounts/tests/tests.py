from django.test import TestCase
from django.urls import reverse
from accounts.models import CustomUser


class AccountsTests(TestCase):
    def setUp(self):
        self.user = CustomUser.objects.create_user(
            username='juan',
            email='juan@example.com',
            password='StrongPassword123!',
            display_name='Juan Dela Cruz',
        )

    def test_signup_creates_user_and_enforces_unique_email(self):
        resp = self.client.post(reverse('accounts:signup'), {
            'username': 'maria',
            'email': 'maria@example.com',
            'display_name': 'Maria Clara',
            'password1': 'StrongPassword123!',
            'password2': 'StrongPassword123!',
        })
        self.assertRedirects(resp, reverse('accounts:login'))
        self.assertTrue(CustomUser.objects.filter(username='maria', role=CustomUser.Roles.USER).exists())

        # Duplicate email fails validation
        dup = self.client.post(reverse('accounts:signup'), {
            'username': 'maria2',
            'email': 'maria@example.com',
            'display_name': 'Maria 2',
            'password1': 'StrongPassword123!',
            'password2': 'StrongPassword123!',
        })
        self.assertEqual(dup.status_code, 200)
        self.assertFormError(dup.context['form'], 'email', 'A user with that email already exists.')

    def test_login_and_logout_flow(self):
        bad = self.client.post(reverse('accounts:login'), {'username': 'juan', 'password': 'wrong'})
        self.assertEqual(bad.status_code, 200)

        good = self.client.post(reverse('accounts:login'), {'username': 'juan', 'password': 'StrongPassword123!'})
        self.assertRedirects(good, reverse('dashboard'))

        out = self.client.post(reverse('accounts:logout'))
        self.assertRedirects(out, reverse('accounts:logged_out'))

    def test_profile_requires_login_and_updates_timestamp(self):
        anon = self.client.get(reverse('accounts:profile'))
        self.assertRedirects(anon, f"{reverse('accounts:login')}?next={reverse('accounts:profile')}")

        self.assertIsNone(self.user.updated_at)
        self.client.force_login(self.user)
        resp = self.client.post(reverse('accounts:profile'), {
            'email': 'juan.updated@example.com',
            'display_name': 'Juan Updated',
        })
        self.assertRedirects(resp, reverse('accounts:profile'))
        self.user.refresh_from_db()
        self.assertEqual(self.user.display_name, 'Juan Updated')
        self.assertIsNotNone(self.user.updated_at)