"""
URL Configuration for Authentication API
----------------------------------------
Defines REST API endpoints for user authentication in AutoRAG.
"""

from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView, TokenVerifyView
from .views import (
    RegisterAPIView,
    LoginAPIView,
    LogoutAPIView,
    DashboardAPIView,
    SignupPageView,
    LoginPageView,
    dashboard_view,
)

urlpatterns = [
    # Registration - replaces /signup/
    path("register/", RegisterAPIView.as_view(), name="api-register"),
    path("signup/", SignupPageView.as_view(), name="signup-page"),  # Template
    # Login - replaces /login/
    path("login/", LoginAPIView.as_view(), name="api-login"),
    path(
        "login/page/", LoginPageView.as_view(), name="login-page"
    ),  # Template
    # Logout - replaces /logout/
    path("logout/", LogoutAPIView.as_view(), name="api-logout"),
    # Dashboard/Profile - replaces /dashboard/
    path("dashboard/", DashboardAPIView.as_view(), name="api-dashboard"),
    path("dashboard/page/", dashboard_view, name="dashboard-page"),  # Template
    # JWT Token Management
    path("token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("token/verify/", TokenVerifyView.as_view(), name="token-verify"),
]
