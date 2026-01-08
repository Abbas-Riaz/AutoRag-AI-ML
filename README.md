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
| /register/` | POST | Register a new user |
| /login/` | POST | Login and get JWT tokens |
| /logout/` | POST | Logout (invalidate refresh token) |
| /token/refresh/` | POST | Refresh JWT access token |



### Headers for authenticated requests:
```http
Authorization: Bearer <access_token>
```

## Issue #5 – File Upload & URL Input System

This module allows users to upload PDF/CSV files and add URLs for content scraping. Users can manage their knowledge base through the dashboard.

### API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/chatbot/upload/pdf/` | POST | Upload PDF file (max 10MB) |
| `/chatbot/upload/csv/` | POST | Upload CSV file (max 5MB) |
| `/chatbot/add-url/` | POST | Add URL for content scraping |
| `/chatbot/uploads/` | GET | List all user uploads (documents & URLs) |
| `/chatbot/uploads/<id>/` | GET | Get details of a specific document |
| `/chatbot/delete/document/<id>/` | DELETE | Delete a document |
| `/chatbot/delete/url/<id>/` | DELETE | Delete a URL |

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

## Issue #6 – Document Parsing & Chunking

This module implements a document processing pipeline that extracts text from uploaded PDFs, CSV files, and URLs, cleans the content, and splits it into optimized chunks for embedding generation.

### Features

- Extract text from PDFs using pdfplumber (primary) and pypdf (fallback)
- Parse CSV files with automatic delimiter detection
- Scrape and extract content from URLs using BeautifulSoup
- Clean and normalize extracted text
- Split text into semantic chunks using LangChain's `RecursiveCharacterTextSplitter`
- Automatic processing triggered via Django signals after upload
- Store chunks in database for embedding generation

### API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/chatbot/process/document/<id>/` | POST | Manually trigger document processing |
| `/chatbot/documents/<id>/chunks/` | GET | View all chunks for a document |
| `/chatbot/processing/status/` | GET | Check processing status of documents |

### Processing Pipeline

```
Upload (File / URL)
      ↓
Django Signal Trigger
      ↓
Text Extraction (PDF / CSV / URL)
      ↓
Text Cleaning & Normalization
      ↓
Chunking (LangChain)
      ↓
Store Document Chunks
      ↓
Ready for Embeddings
```

### Chunking Strategy

- **Chunk size:** 1000 characters
- **Overlap:** 200 characters
- **Separators:** paragraph → sentence → word
- Ensures context continuity and optimal embedding size

### Text Cleaning

- Unicode normalization
- Remove control characters
- Normalize whitespace and line breaks
- Remove PDF artifacts (page numbers, headers, footers)
- Trim unnecessary spacing

### Performance

Typical processing times:

- Small PDF (1-10 pages): 2–5s
- Large PDF (100+ pages): 15–30s
- CSV (10k rows): 5–10s
- URL scraping: 2–10s

### Error Handling

- All extraction, parsing, and scraping errors are caught and logged
- Errors stored in `processing_error` field on document/URL models
- Failed items are retryable via manual processing endpoint
- Detailed logs available for debugging

### Security

- User-level data isolation (users can only access their own chunks)
- JWT authentication required for all endpoints
- Safe failure handling prevents crashes

### Dependencies

```bash
pip install pdfplumber pypdf pandas beautifulsoup4 langchain tiktoken
```

### Testing

Run document processing tests:
```bash
python manage.py test knowledge_base.tests.test_processing
```

Test coverage includes:
- PDF extraction with multiple pages
- CSV parsing with various delimiters
- URL scraping and content extraction
- Text cleaning and normalization
- Chunking with overlap
- Signal-triggered automatic processing


## Task 05: Embeddings & Vector Search

### Features
- Automatic embedding generation using OpenRouter
- Vector storage in PostgreSQL with ArrayField
- Semantic similarity search with cosine similarity
- Batch processing (10 chunks per batch)
- User-isolated search results

### Configuration

**Environment Variables:**
```env
OPENROUTER_API_KEY=your-api-key-here
```

**Settings:**
```python
EMBEDDING_CONFIG = {
    "MODEL": "text-embedding-ada-002",
    "API_BASE": "https://openrouter.ai/api/v1",
    "DIMENSIONS": 1536,
    "BATCH_SIZE": 10,
}
```

### API Endpoints

**Generate Embeddings:**
```bash
POST /chatbot/embeddings/document/<document_id>/
Authorization: Bearer <jwt_token>
```

**Semantic Search:**
```bash
POST /chatbot/search/
Authorization: Bearer <jwt_token>
Content-Type: application/json

{
    "query": "What is the return policy?",
    "top_k": 5
}
```

**Embedding Status:**
```bash
GET /chatbot/embeddings/status/
Authorization: Bearer <jwt_token>
```

### How It Works

1. **Upload Document** → Document processed and chunked (Task 04)
2. **Auto-Embed** → Embeddings generated automatically via Django signals
3. **Store Vectors** → 1536-dimensional vectors stored in PostgreSQL
4. **Search** → Use semantic search to find relevant chunks

### Testing
```bash
# Run all embedding tests
python manage.py test chatbot/test_issue_7_issue-7-embeddings-creation-and-storage

# View embedded chunks
python manage.py show_vectors

# Check embedding status
curl -H "Authorization: Bearer <token>" http://localhost:8000/chatbot/embeddings/status/
```

### Dependencies
- openai
- PostgreSQL with ArrayField support
- OpenRouter API key

---


## issue 09: RAG Implementation (Retrieval + LLM)

### Overview
RAG system combining vector search with LLM to generate context-aware answers from user documents.

### Key Features
- 🤖 AI-powered answers grounded in uploaded documents
- 📚 Source citations with relevance scores
- 🔒 User-isolated queries
- ⚡ ~2-4s response time
- 🎯 No hallucinations (context-only answers)

### API Endpoint
```bash
POST /chatbot/chat/
Authorization: Bearer <jwt_token>

{
    "query": "What are the web development skills?",
    "document_id": 123  # optional
}
```

**Response:**
```json
{
    "status": "success",
    "answer": "The skills include Python, Django, PostgreSQL...",
    "sources": [
        {
            "name": "resume.pdf",
            "relevance_score": 0.8227,
            "preview": "Strong understanding of web workflows..."
        }
    ],
    "chunks_used": 5,
    "model": "openai/gpt-3.5-turbo"
}
```

### How It Works
```
Query → Embedding → Vector Search → Top-5 Chunks → LLM → Answer + Sources
```

1. Generate query embedding
2. Find 5 most relevant chunks (cosine similarity)
3. Build context from chunks
4. LLM generates answer using only provided context
5. Return answer with source citations

### Configuration
```python
LLM_CONFIG = {
    'MODEL': 'openai/gpt-3.5-turbo',
    'API_BASE': 'https://openrouter.ai/api/v1',
    'TEMPERATURE': 0.7,
    'MAX_TOKENS': 500,
    'TOP_CHUNKS': 5,
}
```

### Performance
- Query embedding: ~100-200ms
- Vector search: ~50-100ms  
- LLM generation: 1-3s
- **Total: ~1.5-3.5s**

### Testing
```bash
python manage.py test chatbot.tests.test_task09
```

### Dependencies
- OpenRouter API (GPT-3.5-Turbo)
- Task 05 (Embeddings)
- Task 08 (Vector Search)

### Security
- JWT authentication required
- User-level data isolation
- Context-only responses (no external knowledge)


## issue 12: Conversation History & Context

Enables multi-turn, context-aware conversations by saving chat history and including prior messages in LLM prompts.

### Features
- ✅ Persistent conversation storage (user-isolated)
- ✅ Automatic context inclusion (last 10 messages)
- ✅ New conversation auto-creation
- ✅ Full conversation management (list, view, delete)

### API Endpoints

```http
POST /chatbot/chat/
GET  /chatbot/conversations/
GET  /chatbot/conversations/{id}/
DELETE /chatbot/conversations/{id}/

```
### How It Works
     First message → Creates new conversation with auto-generated title  
    Follow-up → Include conversation_id to continue context  
    LLM context → Last 10 messages automatically added to prompt  
    Storage → All messages saved with role, content, and chunks used

### Security

    🔒 JWT authentication required  
    🔒 Users can only access their own conversations  
    🔒 Cascade delete: removing conversation clears all messages
