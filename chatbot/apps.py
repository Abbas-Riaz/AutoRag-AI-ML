from django.apps import AppConfig

"""
Django app configuration for the chatbot application.
Handles document uploads, embeddings, and chatbot API functionality.
"""


class ChatbotConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "chatbot"
