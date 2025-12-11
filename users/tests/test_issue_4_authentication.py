from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from users.forms import UserRegistrationForm


class UserAuthenticationTest(TestCase):
    """Test suite for user authentication system"""

    def setUp(self):
        """Set up test client and test user"""
        self.client = Client()
        self.signup_url = reverse('signup')
        self.login_url = reverse('login')
        self.logout_url = reverse('logout')
        self.dashboard_url = reverse('dashboard')
        
        # Create a test user
        self.test_user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )

    def test_user_registration_success(self):
        """Test that valid registration creates a user and redirects to login"""
        response = self.client.post(self.signup_url, {
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password1': 'complexpass123',
            'password2': 'complexpass123'
        })
        
        # Check user was created
        self.assertTrue(User.objects.filter(username='newuser').exists())
        
        # Check redirect to login page
        self.assertRedirects(response, self.login_url)
        
        # Check user is NOT auto-logged in
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_user_registration_duplicate_email(self):
        """Test that duplicate email is rejected"""
        form_data = {
            'username': 'anotheruser',
            'email': 'test@example.com',  # Already exists
            'password1': 'complexpass123',
            'password2': 'complexpass123'
        }
        form = UserRegistrationForm(data=form_data)
        
        # Form should be invalid
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)

    def test_user_registration_weak_password(self):
        """Test that weak password is rejected"""
        response = self.client.post(self.signup_url, {
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password1': '123',  # Too short
            'password2': '123'
        })
        
        # Should not create user
        self.assertFalse(User.objects.filter(username='newuser').exists())
        
        # Should stay on signup page
        self.assertEqual(response.status_code, 200)
        
        # Should contain error message
        self.assertContains(response, 'This password is too short')

    def test_user_login_success(self):
        """Test that valid credentials log user in"""
        response = self.client.post(self.login_url, {
            'username': 'testuser',
            'password': 'testpass123'
        })
        
        # Check redirect to dashboard
        self.assertRedirects(response, self.dashboard_url)
        
        # Check user is logged in
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_user_login_invalid_credentials(self):
        """Test that wrong password fails"""
        response = self.client.post(self.login_url, {
            'username': 'testuser',
            'password': 'wrongpassword'
        })
        
        # Should stay on login page
        self.assertEqual(response.status_code, 200)
        
        # User should not be logged in
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_user_logout(self):
        """Test that logout destroys session"""
        # First login
        self.client.login(username='testuser', password='testpass123')
        
        # Then logout
        response = self.client.get(self.logout_url)
        
        # Check redirect to login
        self.assertRedirects(response, self.login_url)
        
        # Check user is logged out
        response = self.client.get(self.dashboard_url)
        self.assertRedirects(response, f'{self.login_url}?next={self.dashboard_url}')

    def test_dashboard_requires_authentication(self):
        """Test that unauthenticated users are redirected to login"""
        response = self.client.get(self.dashboard_url)
        
        # Should redirect to login with 'next' parameter
        self.assertRedirects(response, f'{self.login_url}?next={self.dashboard_url}')

    def test_authenticated_user_can_access_dashboard(self):
        """Test that logged-in users can see dashboard"""
        # Login first
        self.client.login(username='testuser', password='testpass123')
        
        # Access dashboard
        response = self.client.get(self.dashboard_url)
        
        # Should get 200 OK
        self.assertEqual(response.status_code, 200)
        
        # Should use correct template
        self.assertTemplateUsed(response, 'users/dashboard.html')
        
        # Should contain username
        self.assertContains(response, 'testuser')


class UserFormTest(TestCase):
    """Test suite for user forms"""

    def test_registration_form_valid_data(self):
        """Test registration form with valid data"""
        form = UserRegistrationForm(data={
            'username': 'testuser',
            'email': 'test@example.com',
            'password1': 'complexpass123',
            'password2': 'complexpass123'
        })
        self.assertTrue(form.is_valid())

    def test_registration_form_password_mismatch(self):
        """Test registration form with mismatched passwords"""
        form = UserRegistrationForm(data={
            'username': 'testuser',
            'email': 'test@example.com',
            'password1': 'complexpass123',
            'password2': 'differentpass123'
        })
        self.assertFalse(form.is_valid())