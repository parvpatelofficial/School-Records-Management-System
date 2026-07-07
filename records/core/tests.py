from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class PrincipalAuthenticationTests(TestCase):
    def setUp(self):
        self.user_model = get_user_model()

    def test_principal_login_handles_missing_profile_gracefully(self):
        user = self.user_model.objects.create_user(username='plain-user', password='secret123')

        response = self.client.post(
            reverse('core:principal_login'),
            {'username': 'plain-user', 'password': 'secret123'},
            follow=True,
        )

        self.assertContains(response, 'This account is not a principal account.')
        self.assertTemplateUsed(response, 'core/login.html')

    def test_principal_dashboard_redirects_when_profile_is_missing(self):
        user = self.user_model.objects.create_user(username='plain-dashboard-user', password='secret123')
        self.client.force_login(user)

        response = self.client.get(reverse('core:principal_dashboard'), follow=True)

        self.assertRedirects(response, reverse('core:landing'))
        self.assertContains(response, 'Access denied. Principal account required.')
