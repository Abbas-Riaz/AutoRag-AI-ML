from django.test import TestCase
from django.apps import apps
from django.conf import settings

class UsersAppTest(TestCase):
    def test_app_is_registered(self):
        """Test that users app is properly registered"""
        self.assertIn('users', apps.app_configs)
    
    def test_secret_key_is_set(self):
        """Test that SECRET_KEY is configured"""
        self.assertTrue(settings.SECRET_KEY)
        self.assertNotEqual(settings.SECRET_KEY, '')