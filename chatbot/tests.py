from django.test import TestCase
from django.apps import apps
from django.conf import settings

class ChatbotAppTest(TestCase):
    """Test suite for chatbot app configuration and setup"""
    
    def test_app_is_registered(self):
        """Test that chatbot app is properly registered in INSTALLED_APPS"""
        self.assertIn("chatbot", apps.app_configs)
    
    def test_database_connection(self):
        """Test database connection works and can execute queries"""
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            self.assertEqual(result[0], 1)
    
    def test_secret_key_exists(self):
        """Test SECRET_KEY environment variable is set and not empty"""
        self.assertIsNotNone(settings.SECRET_KEY)
        self.assertNotEqual(settings.SECRET_KEY, "")
    
    def test_database_engine_is_postgresql(self):
        """Test database engine is configured to use PostgreSQL"""
        self.assertEqual(
            settings.DATABASES["default"]["ENGINE"], 
            "django.db.backends.postgresql"
        )
    
    def test_database_config_exists(self):
        """Test all required database configuration variables are set"""
        self.assertIsNotNone(settings.DATABASES["default"]["NAME"])
        self.assertIsNotNone(settings.DATABASES["default"]["USER"])
        self.assertIsNotNone(settings.DATABASES["default"]["PASSWORD"])