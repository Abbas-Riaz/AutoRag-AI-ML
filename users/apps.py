from django.apps import AppConfig

"""
Django app configuration for the users application.
Handles user authentication, registration, and profile management.
"""


class UsersConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "users"
