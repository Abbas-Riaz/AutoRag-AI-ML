"""
REST API Views for Authentication
---------------------------------
Converts Django function-based views to DRF API views for AutoRAG.
Provides user registration, login, logout, and profile management via RESTful endpoints.
"""

from chatbot import serializers
from django.shortcuts import render
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from django.contrib.auth import authenticate, logout
from django.contrib.auth.models import User
from django.views.generic import TemplateView

from .serializers import (
    UserRegistrationSerializer,
    UserLoginSerializer,
    UserProfileSerializer,
)


class RegisterAPIView(generics.CreateAPIView):
    """
    API endpoint for user registration.

    Converts the original signup_view() to a REST API.

    Permissions: AllowAny (unauthenticated users can register)
    Methods: POST
    """

    serializer_class = UserRegistrationSerializer
    permission_classes = [permissions.AllowAny]

    def post(self, request, *args, **kwargs):
        """
        Handle user registration via API.

        Equivalent to signup_view() POST method but returns JSON instead of HTML.

        Args:
            request: DRF Request object containing user registration data

        Returns:
            Response: JSON response with success message or validation errors

        Status Codes:
            201: User created successfully
            400: Invalid registration data
        """
        serializer = self.get_serializer(data=request.data)

        if serializer.is_valid():
            user = serializer.save()

            # Generate JWT tokens for immediate login after registration
            refresh = RefreshToken.for_user(user)

            return Response(
                {
                    "success": True,
                    "message": "Account created successfully!",
                    "user": {
                        "id": user.id,
                        "username": user.username,
                        "email": user.email,
                    },
                    "tokens": {
                        "refresh": str(refresh),
                        "access": str(refresh.access_token),
                    },
                },
                status=status.HTTP_201_CREATED,
            )

        # Return validation errors
        return Response(
            {
                "success": False,
                "message": "Registration failed. Please correct the errors below.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


class SignupPageView(TemplateView):
    """Shows the signup form template"""

    template_name = "users/signup.html"


class LoginPageView(TemplateView):
    """Shows the signup form template"""

    template_name = "users/login.html"


class LoginAPIView(APIView):
    """
    API endpoint for user authentication (login).

    Converts the original login_view() to a REST API.

    Permissions: AllowAny (unauthenticated users can login)
    Methods: POST
    """

    permission_classes = [permissions.AllowAny]

    def post(self, request, *args, **kwargs):
        """
        Authenticate user and return JWT tokens.

        Equivalent to login_view() POST method but returns JSON instead of HTML.

        Args:
            request: DRF Request object with username and password

        Returns:
            Response: JSON response with user data and tokens or error message

        Status Codes:
            200: Login successful
            400: Missing credentials
            401: Invalid credentials
        """

        serializer = UserLoginSerializer(data=request.data)

        if serializer.is_valid():
            user = serializer.validated_data["user"]

            # Generate JWT tokens
            refresh = RefreshToken.for_user(user)

            return Response(
                {
                    "success": True,
                    "message": f"Welcome back, {user.username}!",
                    "user": {
                        "id": user.id,
                        "username": user.username,
                        "email": user.email,
                    },
                    "tokens": {
                        "refresh": str(refresh),
                        "access": str(refresh.access_token),
                    },
                }
            )

        # Authentication failed
        return Response(
            {
                "success": False,
                "message": "Invalid username or password.",
                "errors": serializer.errors,
            },
            status=status.HTTP_401_UNAUTHORIZED,
        )


class LogoutAPIView(APIView):
    """
    API endpoint for user logout (token invalidation).

    Converts the original logout_view() to a REST API.

    Permissions: IsAuthenticated (requires valid JWT token)
    Methods: POST
    """

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, *args, **kwargs):
        """
        Blacklist the refresh token to log user out.

        Equivalent to logout_view() but uses JWT token blacklisting.

        Args:
            request: DRF Request object containing refresh token

        Returns:
            Response: JSON response with logout confirmation

        Status Codes:
            205: Logout successful
            400: Invalid or missing token
        """
        try:
            refresh_token = request.data.get("refresh")

            if not refresh_token:
                return Response(
                    {"success": False, "message": "Refresh token is required."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Blacklist the refresh token
            token = RefreshToken(refresh_token)
            token.blacklist()

            # Optionally logout from Django session if using session auth as fallback
            logout(request)

            return Response(
                {"success": True, "message": "You have been logged out successfully."},
                status=status.HTTP_205_RESET_CONTENT,
            )

        except TokenError as e:
            return Response(
                {"success": False, "message": f"Token error: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as e:
            return Response(
                {"success": False, "message": f"Logout failed: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class DashboardAPIView(generics.GenericAPIView):
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user  # ✅ JWT authenticated user

        from chatbot.models import UploadedDocument, ScrapedURL

        documents = UploadedDocument.objects.filter(user=user)
        urls = ScrapedURL.objects.filter(user=user)

        data = {
            "username": user.username,
            "email": user.email,
            "dashboard_stats": {
                "documents_count": documents.count(),
                "urls_count": urls.count(),
                "chatbots_count": 0,
            },
            "uploads": {
                "documents": serializers.UploadedDocumentSerializer(
                    documents, many=True
                ).data,
                "urls": serializers.ScrapedURLSerializer(urls, many=True).data,
            },
        }

        return Response({"success": True, "data": data})


def dashboard_view(request):
    """
    Protected user dashboard.

    Displays user profile information and chatbot management interface.
    Requires authentication - unauthenticated users are redirected to login.

    Args:
        request: HttpRequest object

    Returns:
        HttpResponse: Rendered dashboard page with user context
    """
    return render(request, "users/dashboard.html", {"user": request.user})
