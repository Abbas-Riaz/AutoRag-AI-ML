/**
 * Handles signup form submission via DRF API (JWT)
 */

document.addEventListener('DOMContentLoaded', function () {
  const signupForm = document.getElementById('signup-form');
  if (!signupForm) return;

  const submitBtn = signupForm.querySelector('button[type="submit"]');
  const originalBtnText = submitBtn.textContent;

  let isSubmitting = false;

  signupForm.addEventListener('submit', async function (e) {
    e.preventDefault();

    if (isSubmitting) return;
    isSubmitting = true;

    submitBtn.textContent = 'Creating account...';
    submitBtn.disabled = true;

    // Clear previous errors
    const errorContainer = document.getElementById('error-container');
    const errorList = document.getElementById('error-list');
    if (errorContainer && errorList) {
      errorContainer.classList.add('hidden');
      errorList.innerHTML = '';  // CLEAR COMPLETELY
    }

    const formData = {
      username: document.getElementById('username').value.trim(),
      email: document.getElementById('email').value.trim(),
      password: document.getElementById('password').value,
      password2: document.getElementById('password2').value
    };

    const csrfToken = getCSRFToken();
    if (!csrfToken) {
      alert('CSRF token missing. Refresh the page.');
      resetButton();
      isSubmitting = false;
      return;
    }

    try {
      const response = await fetch('/register/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken
        },
        body: JSON.stringify(formData)
      });

      const data = await response.json();

      if (response.ok && data.success) {
        // Save JWT tokens
        if (data.tokens) {
          localStorage.setItem('access_token', data.tokens.access);
          localStorage.setItem('refresh_token', data.tokens.refresh);
        }

        alert('Account created successfully!');
        window.location.href = '/login/page/';
        return;
      }

      // Show validation errors in page - FIXED VERSION
      if (data.errors && errorContainer && errorList) {
        // Clear list completely
        errorList.innerHTML = '';
        
        // Show container
        errorContainer.classList.remove('hidden');
        
        // Track duplicates
        const shownMessages = new Set();
        
        for (const [field, messages] of Object.entries(data.errors)) {
          // Convert to array if needed
          const messageArray = Array.isArray(messages) ? messages : [messages];
          
          messageArray.forEach(msg => {
            const uniqueKey = `${field}:${msg}`;
            
            // Prevent duplicates
            if (!shownMessages.has(uniqueKey)) {
              shownMessages.add(uniqueKey);
              
              const li = document.createElement('li');
              li.textContent = `${field}: ${msg}`;
              li.className = 'text-red-600';  // Add Tailwind class
              errorList.appendChild(li);
            }
          });
        }
      } else if (data.message) {
        alert(data.message);
      }

    } catch (err) {
      console.error('Signup error:', err);
      alert('Network error. Please check your connection.');

    } finally {
      // ALWAYS reset button
      resetButton();
      isSubmitting = false;
    }
  });

  function resetButton() {
    submitBtn.textContent = originalBtnText;
    submitBtn.disabled = false;
  }

  function getCSRFToken() {
    const csrfInput = document.querySelector('[name=csrfmiddlewaretoken]');
    if (csrfInput && csrfInput.value) return csrfInput.value;

    const cookieMatch = document.cookie.match(/csrftoken=([^;]+)/);
    return cookieMatch ? cookieMatch[1] : null;
  }
});