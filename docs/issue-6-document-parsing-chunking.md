# Issue #6: Document Parsing & Chunking

## Overview

This task implements a **document processing pipeline** that extracts text from uploaded PDFs, CSV files, and URLs, cleans the content, and splits it into optimized chunks for embedding generation. The system combines **custom extractors** with **LangChain's proven text splitters**, following industry best practices for RAG systems.

**Dependencies:** Issue #5 (File Upload & URL Input)  
**Enables:** Issue #7 (Embedding Generation & Vector Search)

---

## Core Objectives

* Extract text from PDFs, CSVs, and URLs
* Clean and normalize extracted content
* Split text into semantic chunks with overlap
* Store chunks in the database
* Track processing status and errors
* Enable automatic processing after upload

---

## Architecture & Design

### Hybrid Processing Approach

**Custom Extractors (High-quality input):**

* **PDFExtractor:** pdfplumber (primary), pypdf (fallback)
* **CSVExtractor:** pandas-based parsing with auto delimiter detection
* **URLScraper:** BeautifulSoup with semantic content extraction

**LangChain (Chunking):**

* `RecursiveCharacterTextSplitter`
* Respects paragraphs and sentence boundaries
* Configurable chunk size and overlap

**Why this approach?**

* Clean, structured input improves embedding quality
* LangChain chunking is production-tested
* Modular and maintainable design

---

## Processing Pipeline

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

---

## Data Models

### DocumentChunk

```python
document / url   # Source reference
user             # Owner
chunk_text       # Chunk content
chunk_index      # Order
token_count      # Estimated tokens
created_at       # Timestamp
embedding_id     # Used in next task
```

**Relationships**

* One document / URL → many chunks
* One user → many chunks

---

## Text Extraction

### PDF

* Multi-page support
* Handles complex layouts and tables
* Fallback mechanism for extraction failures
* Graceful handling of corrupted or empty PDFs

### CSV

* Auto delimiter detection
* Missing values handled safely
* Converted into readable natural-language text
* Row limit enforced to prevent memory issues

### URL

* Removes scripts, styles, nav, footer
* Extracts semantic content (`article`, `main`)
* Timeout and HTTP status validation
* Clean text output

---

## Text Cleaning

* Unicode normalization
* Remove control characters
* Normalize whitespace and line breaks
* Remove PDF artifacts (page numbers)
* Trim unnecessary spacing

**Result:** cleaner chunks → better embeddings → better retrieval

---

## Chunking Strategy (LangChain)

* **Chunk size:** 1000 characters
* **Overlap:** 200 characters
* **Separators:** paragraph → sentence → word

This ensures:

* Context continuity
* Optimal embedding size
* Improved semantic search accuracy

---

## Automation

* Processing triggered automatically via **Django signals**
* No manual action required after upload
* Errors captured and stored for visibility and retry

---

## API Endpoints

### Manual Processing

`POST /api/process/document/<id>/`

### View Chunks

`GET /api/documents/<id>/chunks/`

### Processing Status

`GET /api/processing/status/`

All endpoints:

* Require JWT authentication
* Enforce user data isolation

---

## Error Handling

* Extraction, parsing, and scraping errors are caught
* Errors stored in `processing_error` field
* Failed items are retryable
* Detailed logs available for debugging

---

## Performance

**Typical processing times:**

* Small PDF: 2–5s
* Large PDF: 15–30s
* CSV (10k rows): 5–10s
* URL scraping: 2–10s

**Future optimization:**

* Background processing with Celery
* Bulk database inserts
* Progress tracking

---

## Testing

* Unit tests for extractors and cleaners
* Integration tests for full pipeline
* Signal-triggered processing tested
* 25+ test cases passing

---

## Security Considerations

* File type and size validation
* User-level data isolation
* Safe failure handling (no crashes)

---

## Definition of Done

* ✔ PDF, CSV, URL extraction implemented
* ✔ Text cleaning and chunking complete
* ✔ Chunks stored and indexed
* ✔ Auto-processing via signals
* ✔ Secure, tested, and documented
* ✔ Ready for embedding generation

---

## Outcome

Issue #6 delivers a **production-ready document processing system** that transforms raw user data into clean, structured chunks, forming the backbone of the AutoRAG knowledge base and enabling high-quality semantic search and chatbot responses.

