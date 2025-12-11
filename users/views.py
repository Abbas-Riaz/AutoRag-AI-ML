from django.shortcuts import render, redirect
from django.http import HttpResponse
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import UserRegistrationForm, UserLoginForm
from django.contrib.auth.models import User


def signup_view(request):
    """
    Handle user registration.

    GET: Display the registration form
    POST: Process form submission, create new user account, and redirect to login

    Args:
        request: HttpRequest object

    Returns:
        HttpResponse: Rendered signup page or redirect to dashboard/login

    Redirects:
        - To dashboard if user is already authenticated
        - To login page after successful registration
    """
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Account created successfully! Please login.")
            return redirect("login")
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = UserRegistrationForm()

    return render(request, "users/signup.html", {"form": form})


def login_view(request):
    """
    Handle user login.

    GET: Display the login form
    POST: Authenticate credentials, create session, and redirect to dashboard

    Args:
        request: HttpRequest object

    Returns:
        HttpResponse: Rendered login page or redirect to dashboard

    Redirects:
        - To dashboard if user is already authenticated
        - To dashboard after successful login
    """
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = UserLoginForm(data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get("username")
            password = form.cleaned_data.get("password")
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f"Welcome back, {username}!")
                return redirect("dashboard")
        else:
            messages.error(request, "Invalid username or password.")
    else:
        form = UserLoginForm()

    return render(request, "users/login.html", {"form": form})


def logout_view(request):
    """
    Handle user logout.

    Destroys the user's session and redirects to login page.

    Args:
        request: HttpRequest object

    Returns:
        HttpResponse: Redirect to login page
    """
    logout(request)
    messages.info(request, "You have been logged out successfully.")
    return redirect("login")


@login_required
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
