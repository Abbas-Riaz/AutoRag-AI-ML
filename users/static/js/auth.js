// users/static/js/auth.js (minimal version)
// Just utility functions

window.authUtils = {
  clearFormErrors: function (formId) {
    const form = document.getElementById(formId);
    if (!form) return;

    const errorContainer = form.querySelector('.api-errors');
    if (errorContainer) {
      errorContainer.remove();
    }
  },

  showFormErrors: function (formId, errors) {
    const form = document.getElementById(formId);
    if (!form) return;

    // Create error container if it doesn't exist
    let errorContainer = form.querySelector('.api-errors');
    if (!errorContainer) {
      errorContainer = document.createElement('div');
      errorContainer.className = 'api-errors bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded mb-4';
      form.prepend(errorContainer);
    }

    // Clear previous errors
    errorContainer.innerHTML = '';

    // Add new errors
    const errorList = document.createElement('ul');
    errorList.className = 'list-disc list-inside';

    for (const field in errors) {
      const fieldErrors = Array.isArray(errors[field]) ? errors[field] : [errors[field]];
      fieldErrors.forEach(error => {
        const li = document.createElement('li');
        li.textContent = `${field}: ${error}`;
        errorList.appendChild(li);
      });
    }

    errorContainer.appendChild(errorList);
  }
};