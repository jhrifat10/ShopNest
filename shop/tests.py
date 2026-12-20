from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse


class AuthenticationViewTests(TestCase):
    def test_login_page_renders(self):
        response = self.client.get(reverse('shop:login'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'shop/login.html')

    def test_register_page_renders(self):
        response = self.client.get(reverse('shop:register'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'shop/register.html')

    def test_register_creates_user_and_logs_them_in(self):
        response = self.client.post(
            reverse('shop:register'),
            {
                'username': 'new-shopper',
                'email': 'shopper@example.com',
                'first_name': 'New',
                'last_name': 'Shopper',
                'password1': 'Shopper#StrongPass928',
                'password2': 'Shopper#StrongPass928',
            },
        )

        self.assertRedirects(response, reverse('shop:home'))
        self.assertTrue(User.objects.filter(username='new-shopper').exists())
        self.assertIn('_auth_user_id', self.client.session)

    def test_login_authenticates_user(self):
        user = User.objects.create_user(
            username='existing-shopper',
            password='Shopper#StrongPass928',
        )

        response = self.client.post(
            reverse('shop:login'),
            {
                'username': user.username,
                'password': 'Shopper#StrongPass928',
            },
        )

        self.assertRedirects(response, reverse('shop:home'))
        self.assertIn('_auth_user_id', self.client.session)
