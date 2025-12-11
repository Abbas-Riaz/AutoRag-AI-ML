# Issue #4: Configure User Authentication

## 1. Overview

This task implements a complete user authentication system for AutoRAG, enabling secure signup, login, and profile management. Authentication is critical for the platform as it ensures that only registered users can access the dashboard, upload documents, and manage their custom AI chatbots.

**Key Objectives:**
- Secure user registration and login
- Session management for authenticated users
- Profile dashboard access control
- Foundation for multi-tenant architecture (each user has isolated chatbot data)

## 2. Technical Approach

### Authentication Strategy
We will use Django's built-in authentication system with session-based authentication rather than JWT tokens for the following reasons:

**Why Session-Based Auth:**
- Built-in Django support with minimal configuration
- Secure cookie handling with CSRF protection
- Simpler implementation for web-based dashboard
- Native integration with Django's middleware and decorators
- Better suited for traditional web applications (not APIs initially)

**Future Consideration:** JWT tokens will be added later when implementing the public chatbot API (Task 07) for widget authentication.

### User Model Structure
Django's default User model provides:
- Username
- Email
- Password (automatically hashed with PBKDF2)
- First name, Last name
- is_active, is_staff, is_superuser flags

**Custom Extensions (if needed):** We may extend the User model later to add:
- Company name
- Subscription tier
- API keys for chatbot widgets

## 3. Implementation Details

### 3.1 Models
**File:** `users/models.py`

- Use Django's built-in `User` model from `django.contrib.auth`
- No custom model needed initially
- Future: Create `UserProfile` model with OneToOneField to User for additional fields

### 3.2 Views
**File:** `users/views.py`

**Views to implement:**
1. **SignupView** - Handle user registration
   - Display registration form (GET)
   - Process form submission (POST)
   - Create new user account
   - Redirect to login page

2. **LoginView** - Handle user login
   - Display login form (GET)
   - Authenticate credentials (POST)
   - Create session on success
   - Redirect to dashboard

3. **LogoutView** - Handle user logout
   - Destroy user session
   - Redirect to login page

4. **DashboardView** - Protected user dashboard
   - Require authentication (@login_required)
   - Display user's chatbots and stats
   - Profile information

### 3.3 Forms
**File:** `users/forms.py`

1. **UserRegistrationForm** - Extends `UserCreationForm`
   - Fields: username, email, password1, password2
   - Custom validation for email uniqueness
   - Password strength validation
   - Tailwind CSS styling

2. **UserLoginForm** - Custom login form
   - Fields: username, password
   - Clean, user-friendly error messages
   - Tailwind CSS styling

### 3.4 URL Patterns
**File:** `users/urls.py`
```
/signup/     -> SignupView
/login/      -> LoginView
/logout/     -> LogoutView
/dashboard/  -> DashboardView
```

### 3.5 Templates
**Directory:** `users/templates/`

Templates created:
- `base.html` - Base template with navigation and Tailwind CDN
- `users/signup.html` - Registration page
- `users/login.html` - Login page
- `users/dashboard.html` - User dashboard (protected)

## 4. Security Considerations

### 4.1 Password Security
- Django automatically uses PBKDF2 algorithm with SHA256 hash
- Passwords are salted and hashed, never stored in plain text
- Password validation enforces:
  - Minimum length (8 characters)
  - Not entirely numeric
  - Not too similar to username/email
  - Not a commonly used password

### 4.2 CSRF Protection
- Django's CSRF middleware is enabled by default
- All POST forms include `{% csrf_token %}`
- Protects against Cross-Site Request Forgery attacks

### 4.3 Session Security
- Session cookies are HTTP-only (not accessible via JavaScript)
- Session timeout configured (default: 2 weeks)
- Secure flag enabled in production (HTTPS only)

### 4.4 Login Throttling
- Consider adding django-ratelimit or django-defender
- Prevent brute-force password attacks
- Temporary lockout after N failed attempts

### 4.5 Additional Security Measures
- Use HTTPS in production (SSL/TLS)
- Set `SECURE_BROWSER_XSS_FILTER = True`
- Set `X_FRAME_OPTIONS = 'DENY'`
- Set `SECURE_CONTENT_TYPE_NOSNIFF = True`

## 5. Testing Strategy

### 5.1 Unit Tests
**File:** `users/tests/test_issue_4_authentication.py`

**Test Cases:**
1. `test_user_registration_success` - Valid registration creates user
2. `test_user_registration_duplicate_email` - Duplicate email rejected
3. `test_user_registration_weak_password` - Weak password rejected
4. `test_user_login_success` - Valid credentials log user in
5. `test_user_login_invalid_credentials` - Wrong password fails
6. `test_user_logout` - Logout destroys session
7. `test_dashboard_requires_authentication` - Unauthenticated users redirected to login
8. `test_authenticated_user_can_access_dashboard` - Logged-in users see dashboard
9. `test_registration_form_valid_data` - Form validation with valid data
10. `test_registration_form_password_mismatch` - Form validation with password mismatch

### 5.2 Integration Tests
- Test complete signup → login → dashboard flow
- Test session persistence across requests

### 5.3 Manual Testing Checklist
- [x] Signup with valid credentials succeeds
- [x] Signup with duplicate email fails gracefully
- [x] Login with correct credentials works
- [x] Login with wrong password shows error
- [x] Dashboard requires login
- [x] Logout works and destroys session
- [x] Session persists across page refreshes
- [x] Password validation enforces rules

## 6. Database Schema Changes

### 6.1 Default Django Auth Tables
Django's auth system automatically creates these tables:
- `auth_user` - Core user data
- `auth_group` - User groups (for permissions)
- `auth_permission` - Permission definitions
- `django_session` - Session storage

### 6.2 Migration Commands
```bash
python manage.py makemigrations
python manage.py migrate
```

### 6.3 Future Schema Extensions
If we create a `UserProfile` model later:
- `users_userprofile` table
- Foreign key to `auth_user`
- Fields: company_name, subscription_tier, api_key, etc.

## 7. Configuration Changes

### 7.1 Settings to Update
**File:** `autorag/settings.py`
```python
# Redirect URLs after login/logout
LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'dashboard'
LOGOUT_REDIRECT_URL = 'login'

# Session settings
SESSION_COOKIE_AGE = 1209600  # 2 weeks in seconds
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SECURE = False  # Set to True in production with HTTPS
```

### 7.2 Apps Configuration
Ensure in `INSTALLED_APPS`:
```python
INSTALLED_APPS = [
    'django.contrib.auth',  # Required for authentication
    'django.contrib.contenttypes',
    'django.contrib.sessions',  # Required for sessions
    # ... other apps
    'users',
]
```

### 7.3 Middleware Configuration
Ensure in `MIDDLEWARE`:
```python
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',  # Required
    'django.middleware.csrf.CsrfViewMiddleware',  # Required for CSRF
    'django.contrib.auth.middleware.AuthenticationMiddleware',  # Required
    # ... other middleware
]
```

## 8. Dependencies

### Required Packages
All authentication functionality uses Django's built-in packages. No additional dependencies needed for basic implementation.

### Frontend
- Tailwind CSS (via CDN)

### Optional Packages (Future Enhancement)
- `django-allauth` - Social authentication (Google, GitHub login)
- `django-ratelimit` - Rate limiting for login attempts
- `django-defender` - Brute-force protection

## 9. Definition of Done

Task 04 is complete when:
- [x] Users can register with email, username, and password
- [x] Registration form validates input and prevents duplicates
- [x] Users can login with correct credentials
- [x] Login redirects to dashboard on success
- [x] Dashboard is protected (requires authentication)
- [x] Users can logout successfully
- [x] All security measures implemented (CSRF, password hashing, session security)
- [x] All unit tests pass (10 test cases)
- [x] Manual testing checklist completed
- [x] Code is documented with docstrings
- [x] README updated with authentication instructions

## 10. Prerequisites Knowledge

Before implementing this task, you should understand:
1. Django Models (User model)
2. Django Forms (UserCreationForm, custom forms)
3. Django Views (function-based views)
4. Django Templates (HTML with template tags)
5. Django URLs (URL routing)
6. Django Authentication (login, logout, decorators)
7. Django Sessions (how login sessions work)

## 11. References

- [Django Authentication System Docs](https://docs.djangoproject.com/en/stable/topics/auth/)
- [Django UserCreationForm](https://docs.djangoproject.com/en/stable/topics/auth/default/#django.contrib.auth.forms.UserCreationForm)
- [Django Login/Logout Views](https://docs.djangoproject.com/en/stable/topics/auth/default/#authentication-in-web-requests)
- [OWASP Authentication Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html)