document.addEventListener('DOMContentLoaded', function () {
  const loginForm = document.getElementById('login-form');
  if (!loginForm) return;

  loginForm.addEventListener('submit', async function (e) {
    e.preventDefault();

    // Get form data
    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;

    // Get CSRF token
    let csrfToken = '';
    const csrfInput = document.querySelector('[name=csrfmiddlewaretoken]');
    if (csrfInput) csrfToken = csrfInput.value;

    // Get submit button
    const submitBtn = loginForm.querySelector('button[type="submit"]');
    const originalText = submitBtn.textContent;

    // Show loading state
    submitBtn.textContent = 'Logging in...';
    submitBtn.disabled = true;

    // Hide error
    const errorContainer = document.getElementById('error-container');
    if (errorContainer) errorContainer.classList.add('hidden');

    try {
      // Call login API
      const response = await fetch('/login/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken
        },
        body: JSON.stringify({ username, password })
      });

      const data = await response.json();

      if (data.success) {
        // Store tokens
        if (data.tokens) {
          localStorage.setItem('access_token', data.tokens.access);
          localStorage.setItem('refresh_token', data.tokens.refresh);
        }

        // Reset button before redirect
        submitBtn.textContent = originalText;
        submitBtn.disabled = false;

        // Redirect
        window.location.href = '/dashboard/page/';

      } else {
        // Show error
        if (errorContainer) {
          errorContainer.textContent = data.message || 'Invalid credentials';
          errorContainer.classList.remove('hidden');
        }
      }

    } catch (error) {
      console.error('Login error:', error);

      // Show error
      if (errorContainer) {
        errorContainer.textContent = 'Network error. Please try again.';
        errorContainer.classList.remove('hidden');
      }

    } finally {
      // ALWAYS reset button (safety net)
      submitBtn.textContent = originalText;
      submitBtn.disabled = false;
    }
  });
});