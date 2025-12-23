# Issue #5: File Upload & URL Input System - Complete Implementation

## 1. Overview

This task implements a complete file upload and URL management system with a functional dashboard. Users can upload PDFs and CSVs, add URLs for scraping, view their uploads, and manage their knowledge base through an intuitive web interface.

**What Was Built:**
- ✅ REST API endpoints for file upload (PDF, CSV)
- ✅ REST API endpoints for URL submission
- ✅ REST API endpoints for listing and deleting uploads
- ✅ Django dashboard with upload interface
- ✅ File validation (size, type, MIME)
- ✅ URL validation with SSRF protection
- ✅ User authentication and isolation
- ✅ Statistics display (total documents, URLs)
- ✅ Delete functionality with confirmation

**Related Issues:** #4 (User Authentication), Foundation for #6 (Document Processing)

---

## 2. Features Implemented

### 2.1 API Endpoints

**File Upload:**
- `POST /chatbot/upload/pdf/` - Upload PDF files (max 10MB)
- `POST /chatbot/upload/csv/` - Upload CSV files (max 5MB)

**URL Management:**
- `POST /chatbot/add-url/` - Add URL for content scraping

**Data Retrieval:**
- `GET /chatbot/uploads/` - List all user's documents and URLs

**Document Management:**
- `GET /chatbot/uploads/<id>/` - Get specific document details
- `DELETE /chatbot/delete/document/<id>/` - Delete document
- `DELETE /chatbot/delete/url/<id>/` - Delete URL

### 2.2 Dashboard Features

**Upload Page:**
- Drag-and-drop file upload
- File type selection (PDF/CSV)
- URL input form
- Real-time upload feedback
- Error handling with user-friendly messages

**My Uploads Page:**
- List all uploaded documents
- List all added URLs
- File details (name, size, date)
- Delete buttons with confirmation
- Statistics display

**Dashboard Home:**
- Total documents count
- Total URLs count
- Quick upload access

---

## 3. Technical Implementation

### 3.1 Models

**UploadedDocument Model:**
```python
class UploadedDocument(models.Model):
    user = ForeignKey(User)               # Owner
    file = FileField                      # Actual file
    file_name = CharField                 # Sanitized name
    file_type = CharField                 # 'pdf' or 'csv'
    file_size = IntegerField              # Bytes
    uploaded_at = DateTimeField           # Timestamp
    is_processed = BooleanField           # Embedding status
```

**ScrapedURL Model:**
```python
class ScrapedURL(models.Model):
    user = ForeignKey(User)               # Owner
    url = URLField                        # Web address
    title = CharField                     # Page title
    added_at = DateTimeField              # Timestamp
    last_scraped = DateTimeField          # Last fetch
    is_active = BooleanField              # Enabled/disabled
    scrape_status = CharField             # pending/success/failed
```

### 3.2 Validation

**PDF Validation:**
- Maximum size: 10MB
- Extension: `.pdf` only
- MIME type: `application/pdf`
- Content verification using python-magic-bin

**CSV Validation:**
- Maximum size: 5MB
- Extension: `.csv` only
- MIME type: `text/csv`, `text/plain`, or `application/csv`
- Content verification

**URL Validation:**
- Format check (valid HTTP/HTTPS)
- Accessibility check (HTTP HEAD request)
- SSRF protection (blocks localhost, private IPs)
- Timeout: 5 seconds

**Filename Sanitization:**
- Removes special characters
- Prevents path traversal attacks
- Adds UUID for uniqueness
- Limits length to 50 characters

### 3.3 Security

**Authentication:**
- JWT token required for all API endpoints
- Token in header: `Authorization: Bearer <token>`
- User isolation (can only access own data)

**File Security:**
- MIME type verification (not just extension)
- Size limits prevent DOS attacks
- Filename sanitization prevents exploits
- User-specific storage isolation



