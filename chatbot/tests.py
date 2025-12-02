from django.test import TestCase
from django.apps import apps


class ChatbotAppTest(TestCase):
    def test_app_is_registered(self):
        """Test that chatbot app is properly registered"""
        self.assertIn("chatbot", apps.app_configs)

    def test_database_connection(self):
        """Test database connection works"""
        from django.db import connection

        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            self.assertEqual(result[0], 1)
