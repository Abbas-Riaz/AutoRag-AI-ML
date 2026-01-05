# Issue #7: Generate Embeddings and Store in pgvector

## Overview

Task 05 implements vector embedding generation using OpenRouter's text-embedding-ada-002 model and stores embeddings in PostgreSQL with ArrayField. This enables semantic search capabilities for the RAG (Retrieval Augmented Generation) chatbot system.

**Key Components:**
- Embedding generation via OpenRouter API
- Vector storage in PostgreSQL
- Cosine similarity search
- Automatic embedding generation via Django signals
- Manual embedding generation API endpoints

---

## Implementation

### 1. Architecture
```
Document Upload
    ↓
Extract & Chunk (Task 04)
    ↓
Generate Embeddings (Task 05)
    ↓
Store in PostgreSQL
    ↓
Enable Semantic Search
```

### 2. Technology Stack

- **Embedding Model:** text-embedding-ada-002 (1536 dimensions)
- **API:** OpenRouter (https://openrouter.ai/api/v1)
- **Storage:** PostgreSQL ArrayField
- **Search:** Cosine similarity (Python implementation)
- **Batch Processing:** 10 chunks per batch

### 3. Key Features

**Automatic Processing:**
- Embeddings generated automatically after document upload
- Triggered via Django signals
- No manual intervention required

**Batch Processing:**
- Processes chunks in batches of 10
- Prevents rate limiting
- Progress logging

**Vector Search:**
- Cosine similarity calculation
- User-isolated search results
- Top-K results retrieval
- Document/URL filtering

---

## API Endpoints

### Generate Embeddings
```http
POST /api/embeddings/document/<document_id>/
Authorization: Bearer <jwt_token>

Response:
{
    "status": "success",
    "message": "Embeddings generated successfully",
    "embedded_chunks": 15,
    "total_chunks": 15
}
```

### Get Embedding Status
```http
GET /api/embeddings/status/
Authorization: Bearer <jwt_token>

Response:
{
    "status": "success",
    "data": {
        "total_chunks": 50,
        "embedded_chunks": 45,
        "pending_chunks": 5,
        "embedding_model": "text-embedding-ada-002",
        "dimensions": 1536
    }
}
```

### Semantic Search
```http
POST /api/search/
Authorization: Bearer <jwt_token>
Content-Type: application/json

Body:
{
    "query": "What is the return policy?",
    "top_k": 5,
    "document_id": 123  // optional
}

Response:
{
    "status": "success",
    "query": "What is the return policy?",
    "results_count": 5,
    "results": [
        {
            "chunk_id": 45,
            "chunk_text": "Our return policy allows...",
            "chunk_index": 3,
            "similarity_score": 0.9234,
            "source_type": "document",
            "source_name": "policies.pdf"
        }
    ]
}
```

---

## Configuration

### Settings (`autorag/settings.py`)
```python
OPENROUTER_API_KEY = config('OPENROUTER_API_KEY')

EMBEDDING_CONFIG = {
    "MODEL": "text-embedding-ada-002",
    "API_BASE": "https://openrouter.ai/api/v1",
    "DIMENSIONS": 1536,
    "BATCH_SIZE": 10,
}
```

### Environment Variables (`.env`)
```
OPENROUTER_API_KEY=your-api-key-here
```

---

## Database Schema

**DocumentChunk Model (Updated):**
```python
embedding = ArrayField(FloatField(), size=1536, null=True)
embedding_model = CharField(max_length=100, null=True)
embedding_created_at = DateTimeField(null=True)
```

---

## Usage

### Automatic (Recommended)

Upload document → Automatically embedded

### Manual
```python
from chatbot.services.embedding_service import EmbeddingService

service = EmbeddingService()
service.embed_document(document_id=123)
```

### Search
```python
from chatbot.services.vector_search import VectorSearchService

search = VectorSearchService()
results = search.similarity_search(
    query="return policy",
    user_id=1,
    top_k=5
)

for chunk, score in results:
    print(f"{score:.4f}: {chunk.chunk_text[:100]}")
```

---

## Testing
```bash
# Run all Task 05 tests
python manage.py test chatbot.tests.test_task05

# Run specific test class
python manage.py test chatbot.tests.test_task05.EmbeddingServiceTest

# View embedded chunks
python manage.py show_vectors --limit 10
```

---

## Performance

- **Embedding Generation:** ~1-2 seconds per batch (10 chunks)
- **Search Speed:** <100ms for 1000 chunks
- **Storage:** 6KB per chunk (1536 floats)

---

## Future Enhancements

- pgvector extension for faster similarity search
- Embedding caching
- Async embedding generation with Celery
- Support for other embedding models
- Dimension reduction (PCA)

---

## Definition of Done

- [x] Embedding service integrated with OpenRouter
- [x] Vectors stored in PostgreSQL
- [x] Automatic embedding generation working
- [x] Manual embedding API endpoints
- [x] Cosine similarity search implemented
- [x] User isolation enforced
- [x] 25+ tests passing
- [x] Documentation complete

---

**Task Owner:** Abbas Riaz  
**Status:** Complete ✅  
**Dependencies:** Task 04 (Document Chunking)  
**Enables:** Task 06 (RAG Implementation)