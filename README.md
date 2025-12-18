# AutoRAG – Self-Service Custom AI Chatbot

AutoRAG is a self-service SaaS platform that enables businesses to create custom AI-powered chatbots using their own documents and websites.

## Tech Stack

- **Backend:** Django, Django REST Framework
- **Database:** PostgreSQL with pgvector
- **AI/ML:** LangChain, OpenAI API
- **Frontend:** JavaScript, HTML, CSS
- **DevOps:** Docker, GitHub Actions

## Prerequisites

Before running this project, make sure you have the following installed:

- Python 3.10 or higher
- PostgreSQL 12 or higher
- Git

## Database Setup

1. Create PostgreSQL database:
```bash
createdb autorag_db
```

2. Create `.env` file in project root and add:
```env
SECRET_KEY=your-generated-secret-key
DB_NAME=autorag_db
DB_USER=postgres
DB_PASSWORD=your-password
DB_HOST=localhost
DB_PORT=5432
```

3. Run migrations:
```bash
python manage.py makemigrations
python manage.py migrate
```

**Note:** Never commit `.env` file to Git. Use `.env.example` as a template.

## Media Files

Uploaded files (PDF/CSV) are stored in the `media/` folder. To avoid committing large files, add the following to `.gitignore`:
```gitignore
/media/

.env
```

## How to Run

1. Apply database migrations:
```bash
python manage.py migrate
```

2. Create a superuser (admin account):
```bash
python manage.py createsuperuser
```

3. Start the development server:
```bash
python manage.py runserver
```


## Authentication (DRF APIs)

All authentication is now token-based via Django REST Framework.

### Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/register/` | POST | Register a new user |
| `/api/login/` | POST | Login and get JWT tokens |
| `/api/logout/` | POST | Logout (invalidate refresh token) |
| `/api/token/refresh/` | POST | Refresh JWT access token |



### Headers for authenticated requests:
```http
Authorization: Bearer <access_token>
```

## Issue #5 – File Upload & URL Input System

This module allows users to upload PDF/CSV files and add URLs for content scraping. Users can manage their knowledge base through the dashboard.

### API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/upload/pdf/` | POST | Upload PDF file (max 10MB) |
| `/api/upload/csv/` | POST | Upload CSV file (max 5MB) |
| `/api/add-url/` | POST | Add URL for content scraping |
| `/api/uploads/` | GET | List all user uploads (documents & URLs) |
| `/api/uploads/<id>/` | GET | Get details of a specific document |
| `/api/delete/document/<id>/` | DELETE | Delete a document |
| `/api/delete/url/<id>/` | DELETE | Delete a URL |

### File Validation

- **PDF:** Max 10MB, `.pdf` extension, MIME `application/pdf`
- **CSV:** Max 5MB, `.csv` extension, MIME `text/csv` or `text/plain`
- **Filename Sanitization:** Removes special characters, adds UUID, limits length

### URL Validation

- Must start with `http://` or `https://`
- Blocks localhost/private IPs (SSRF protection)
- HTTP HEAD request to check accessibility
- Timeout 5 seconds

### Security

- JWT authentication required for all endpoints
- Users can only access their own documents/URLs
- MIME type verification for files
- User-specific storage isolation
- SSRF protection for URLs

### Dashboard Features

- Upload PDFs/CSVs
- Add URLs for scraping
- List all uploaded documents and URLs
- Real-time stats: total documents, total URLs
- Delete items with confirmation
- Responsive UI (mobile & desktop)

## Running Tests

All tests are written using Django's `TestCase` and DRF `APIClient`.
```bash
python manage.py test
```

### Key Test Cases Include:

- User registration, login, logout
- JWT token refresh
- File upload validations (PDF/CSV)
- URL validation and SSRF protection
- List uploads endpoint
- Delete document/URL functionality
- Serializer validation and filename sanitization

## Notes

- Make sure `media/` folder exists in project root before uploading files.
- For testing APIs, you can use `api.http` (VSCode REST Client) or Postman.