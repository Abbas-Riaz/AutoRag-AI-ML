"""
Serializers for Authentication API
----------------------------------
Defines data validation and serialization for user authentication operations.
"""

from rest_framework import serializers
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth import authenticate


class UserRegistrationSerializer(serializers.ModelSerializer):
    """
    Serializer for user registration via API.

    Handles user creation with password validation and confirmation.

    Fields:
        username: Unique username for the user
        email: Valid email address (required)
        password: Secure password (validated)
        password2: Password confirmation
    """

    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={"input_type": "password"},
    )
    password2 = serializers.CharField(
        write_only=True,
        required=True,
        style={"input_type": "password"},
        help_text="Enter the same password as above for verification.",
    )

    class Meta:
        model = User
        fields = ("username", "email", "password", "password2")
        extra_kwargs = {"email": {"required": True}, "username": {"required": True}}

    def validate(self, attrs):
        """
        Validate registration data.

        Args:
            attrs: Dictionary of serializer field values

        Returns:
            dict: Validated attributes

        Raises:
            serializers.ValidationError: If passwords don't match
        """
        if attrs["password"] != attrs["password2"]:
            raise serializers.ValidationError(
                {"password": "Password fields didn't match."}
            )
        return attrs

    def create(self, validated_data):
        """
        Create and save a new user instance.

        Args:
            validated_data: Validated serializer data

        Returns:
            User: Created user instance
        """
        # Remove password2 from validated data
        validated_data.pop("password2")

        user = User.objects.create_user(
            username=validated_data["username"],
            email=validated_data["email"],
            password=validated_data["password"],
        )
        return user


class UserLoginSerializer(serializers.Serializer):
    """
    Serializer for user login via API.

    Validates username and password for authentication.
    """

    username = serializers.CharField(required=True)
    password = serializers.CharField(
        required=True, style={"input_type": "password"}, write_only=True
    )

    def validate(self, attrs):
        """
        Validate login credentials.

        Args:
            attrs: Dictionary with username and password

        Returns:
            dict: Validated attributes with user instance if valid

        Raises:
            serializers.ValidationError: If credentials are invalid
        """
        username = attrs.get("username")
        password = attrs.get("password")

        if username and password:
            user = authenticate(username=username, password=password)

            if not user:
                raise serializers.ValidationError(
                    "Unable to log in with provided credentials.", code="authorization"
                )
        else:
            raise serializers.ValidationError(
                "Must include 'username' and 'password'.", code="authorization"
            )

        attrs["user"] = user
        return attrs


class UserProfileSerializer(serializers.ModelSerializer):
    """
    Serializer for user profile data.

    Returns user information for authenticated users.
    """

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "date_joined",
            "last_login",
        )
        read_only_fields = ("id", "date_joined", "last_login")
