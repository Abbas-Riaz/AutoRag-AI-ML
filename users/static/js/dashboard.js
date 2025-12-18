class DashboardManager {
  constructor() {
    this.baseURL = '/chatbot';
    this.currentTab = 'documents';
    this.documents = [];
    this.urls = [];
    this.initialize();
  }

  initialize() {
    if (!this.checkAuth()) return;
    this.displayUsername();
    this.setupEventListeners();
    this.loadStats();
    this.loadUploads();
  }

  // Display username
  displayUsername() {
    const el = document.getElementById('welcome-message');
    if (!el) return;

    const token = localStorage.getItem('access_token');
    if (!token) {
      el.textContent = 'Welcome, Guest!';
      return;
    }

    fetch('/dashboard/', {
      headers: {
        Authorization: 'Bearer ' + token
      }
    })
      .then(res => res.json())
      .then(data => {
        el.textContent = 'Welcome, ' + data.data.username + '!';
      })
      .catch(() => {
        el.textContent = 'Welcome, User!';
      });
  }

  checkAuth() {
    const token = localStorage.getItem('access_token');
    if (!token) {
      window.location.href = '/login/page/';
      return false;
    }
    return true;
  }

  getAuthHeader() {
    const token = localStorage.getItem('access_token');
    return { Authorization: 'Bearer ' + token };
  }

  getCSRFToken() {
    const csrfInput = document.querySelector('[name=csrfmiddlewaretoken]');
    return csrfInput ? csrfInput.value : '';
  }

  setupEventListeners() {
    const fileForm = document.getElementById('file-upload-form');
    if (fileForm) {
      fileForm.addEventListener('submit', e => {
        e.preventDefault();
        e.stopPropagation();
        this.handleFileUpload(e);
        return false;
      });

      const fileInput = document.getElementById('file-input');
      if (fileInput) fileInput.addEventListener('change', e => this.handleFileSelect(e));
    }

    const urlForm = document.getElementById('url-upload-form');
    if (urlForm) {
      urlForm.addEventListener('submit', e => {
        e.preventDefault();
        this.handleUrlUpload(e);
        return false;
      });
    }
  }

  handleFileSelect(e) {
    const file = e.target.files[0];
    if (!file) return;

    const selectedFileDiv = document.getElementById('selected-file');
    const filenameSpan = document.getElementById('filename');
    const filesizeSpan = document.getElementById('filesize');

    if (file.size > 5 * 1024 * 1024) {
      alert('File must be less than 5MB');
      e.target.value = '';
      return;
    }

    if (!file.name.match(/\.(pdf|csv)$/i)) {
      alert('Only PDF and CSV files allowed');
      e.target.value = '';
      return;
    }

    filenameSpan.textContent = file.name;
    filesizeSpan.textContent = this.formatFileSize(file.size);
    selectedFileDiv.classList.remove('hidden');
  }

  async handleFileUpload(e) {
    const fileInput = document.getElementById('file-input');
    const file = fileInput.files[0];
    if (!file) return alert('Please select a file');

    const fileType = file.name.toLowerCase().endsWith('.pdf') ? 'pdf' : 'csv';
    const formData = new FormData();
    formData.append('file', file);

    const csrfToken = this.getCSRFToken();
    if (csrfToken) formData.append('csrfmiddlewaretoken', csrfToken);

    try {
      const response = await fetch(`${this.baseURL}/upload/${fileType}/`, {
        method: 'POST',
        headers: this.getAuthHeader(),
        body: formData
      });

      const data = await response.json();
      if (response.ok) {
        alert(`${fileType.toUpperCase()} uploaded successfully!`);
        fileInput.value = '';
        document.getElementById('selected-file').classList.add('hidden');
        this.loadUploads();
        this.loadStats();
      } else {
        alert('Upload failed: ' + (data.detail || data.message || 'Unknown error'));
      }
    } catch (error) {
      console.error('Upload error:', error);
      alert('Network error. Please check console for details.');
    }
  }

  async handleUrlUpload(e) {
    const urlInput = document.getElementById('url-input');
    const url = urlInput.value.trim();
    if (!url) return alert('Please enter a URL');

    try {
      const response = await fetch(`${this.baseURL}/add-url/`, {
        method: 'POST',
        headers: { ...this.getAuthHeader(), 'Content-Type': 'application/json', 'X-CSRFToken': this.getCSRFToken() },
        body: JSON.stringify({ url: url })
      });

      const data = await response.json();
      if (response.ok) {
        alert('URL added successfully!');
        urlInput.value = '';
        this.loadUploads();
        this.loadStats();
      } else {
        alert('Failed to add URL: ' + (data.detail || data.message || 'Unknown error'));
      }
    } catch (error) {
      console.error('URL upload error:', error);
      alert('Network error. Please try again.');
    }
  }

  async loadStats() {
    try {
      const response = await fetch(`${this.baseURL}/uploads/`, { headers: this.getAuthHeader() });
      if (!response.ok) return;

      const data = await response.json();
      const docs = data.data.documents || [];
      const urls = data.data.urls || [];

      document.getElementById('documents-count').textContent = docs.length;
      document.getElementById('urls-count').textContent = urls.length;
    } catch (error) {
      console.error('Error loading stats:', error);
    }
  }

  async loadUploads() {
    try {
      const response = await fetch(`${this.baseURL}/uploads/`, { headers: this.getAuthHeader() });
      if (!response.ok) return;

      const data = await response.json();
      this.documents = data.data.documents || [];
      this.urls = data.data.urls || [];
      this.renderUploads();
    } catch (error) {
      console.error('Error loading uploads:', error);
    }
  }

  renderUploads() {
    this.renderDocuments();
    this.renderURLs();
  }

  renderDocuments() {
    const tbody = document.getElementById('documents-table-body');
    const emptyDiv = document.getElementById('documents-empty');
    if (!this.documents.length) {
      tbody.innerHTML = '';
      if (emptyDiv) emptyDiv.classList.remove('hidden');
      return;
    }
    if (emptyDiv) emptyDiv.classList.add('hidden');

    tbody.innerHTML = this.documents.map(doc => `
      <tr>
        <td>${doc.file_name}</td>
        <td>${doc.file_type.toUpperCase()}</td>
        <td>${this.formatFileSize(doc.file_size)}</td>
        <td>${new Date(doc.uploaded_at).toLocaleDateString()}</td>
        <td>${doc.is_processed ? 'Processed' : 'Pending'}</td>
        <td>
          ${doc.file_url ? `<a href="${doc.file_url}" target="_blank">View</a>` : ''}
          <button onclick="dashboard.deleteUpload('document', ${doc.id})">Delete</button>
        </td>
      </tr>
    `).join('');
  }

  renderURLs() {
    const tbody = document.getElementById('urls-table-body');
    const emptyDiv = document.getElementById('urls-empty');
    if (!this.urls.length) {
      tbody.innerHTML = '';
      if (emptyDiv) emptyDiv.classList.remove('hidden');
      return;
    }
    if (emptyDiv) emptyDiv.classList.add('hidden');

    tbody.innerHTML = this.urls.map(url => `
      <tr>
        <td>${url.url}</td>
        <td>${url.title || 'N/A'}</td>
        <td>${new Date(url.added_at).toLocaleDateString()}</td>
        <td>${url.scrape_status.charAt(0).toUpperCase() + url.scrape_status.slice(1)}</td>
        <td>
          <button onclick="dashboard.deleteUpload('url', ${url.id})">Delete</button>
        </td>
      </tr>
    `).join('');
  }

  async deleteUpload(type, id) {
    if (!confirm(`Are you sure you want to delete this ${type}?`)) return;
    try {
      const response = await fetch(`${this.baseURL}/delete/${type}/${id}/`, {
        method: 'DELETE',
        headers: this.getAuthHeader()
      });
      if (response.ok) {
        alert(`${type.charAt(0).toUpperCase() + type.slice(1)} deleted successfully`);
        this.loadUploads();
        this.loadStats();
      } else alert('Failed to delete');
    } catch (error) {
      console.error('Delete error:', error);
      alert('Network error');
    }
  }

  showTab(tabName) {
    this.currentTab = tabName;

    const docsBtn = document.getElementById('tab-documents');
    const urlsBtn = document.getElementById('tab-urls');

    if (docsBtn && urlsBtn) {
      docsBtn.className = tabName === 'documents' ? 'active-tab' : '';
      urlsBtn.className = tabName === 'urls' ? 'active-tab' : '';
    }

    const docsTab = document.getElementById('documents-tab');
    const urlsTab = document.getElementById('urls-tab');

    if (docsTab) docsTab.classList.toggle('hidden', tabName !== 'documents');
    if (urlsTab) urlsTab.classList.toggle('hidden', tabName !== 'urls');
  }

  formatFileSize(bytes) {
    if (!bytes || bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  }
}

// Global functions
function showTab(tabName) {
  if (window.dashboard) window.dashboard.showTab(tabName);
}

// Initialize
document.addEventListener('DOMContentLoaded', () => {
  window.dashboard = new DashboardManager();
});
