# Issue #9: RAG Query API (Retrieval + LLM)

## Overview

This task implements the **core Retrieval-Augmented Generation (RAG) query pipeline**, combining **vector-based retrieval** with a **Large Language Model (LLM)** to generate accurate, context-aware responses from user documents.

The API retrieves the most relevant document chunks using **semantic similarity search**, injects them as context into the LLM prompt, and returns a grounded response — without hallucinations or external knowledge.

**Dependencies:**
- Issue #7 (Embedding Generation & Vector Search)
- Issue #8 (LLM Integration)

**Enables:**
- Issue #10 (Conversation History & Chat Persistence)

---

## Core Objectives

- Create a secure RAG query API endpoint
- Fetch top-K relevant chunks using vector similarity
- Build a structured context prompt
- Generate answers using an LLM
- Return source metadata with responses
- Enforce user-level data isolation

---

## Architecture & Design

### RAG Pipeline Design

This implementation follows the **standard industry RAG architecture**:

```
User Query
   ↓
Query Embedding
   ↓
Vector Similarity Search
   ↓
Top-K Relevant Chunks
   ↓
Prompt Construction
   ↓
LLM Response Generation
   ↓
Answer + Sources
```

### Key Design Principles

- **Retrieval-first**: LLM never answers without context
- **Context-bounded generation**: prevents hallucinations
- **Stateless API**: no conversation storage in this issue
- **Modular services**: easy to extend later

---

## System Components

### Vector Search Layer

- Uses pre-generated embeddings (Issue #7)
- Cosine similarity for ranking
- User-level filtering for security
- Optional filtering by document or URL

### LLM Layer

- OpenRouter-compatible LLM client
- Configurable model, temperature, and token limits
- Prompt strictly constrained to retrieved context

### API Layer

- Django REST Framework
- JWT authentication required
- Clean request/response schema

---

## Processing Flow

```
POST /api/chat/
      ↓
Validate Query
      ↓
Generate Query Embedding
      ↓
Similarity Search (Top-K Chunks)
      ↓
Build Context String
      ↓
Construct Prompt
      ↓
Call LLM
      ↓
Return Answer + Sources
```

---

## API Endpoint

### Generate RAG Answer

**Endpoint**

```http
POST http://127.0.0.1:8000/chatbot/chat/
Authorization: Bearer {{access_token}}
Content-Type: application/json
```

**Request Body**

```json


{
    "query": " web development skill detail"
}
```

*Note: `document_id` is optional*

**Response**

```json

{
  "status": "success",
  "answer": "The web development skills detailed in the provided context include:\n- Python\n- Django\n- Django REST Framework\n- HTML\n- CSS\n- JavaScript\n- PostgreSQL\n- MySQL\n- Git\n- VS Code\n\nThese skills are mentioned in the context under the \"Technical Knowledge\" section, indicating proficiency in these areas for web development and testing purposes (Document: sqa_6f5504f0.pdf, Document: sqa_5d6c0cd0.pdf).",
  "sources": [
    {
      "type": "document",
      "name": "sqa_6f5504f0.pdf",
      "id": 49,
      "chunk_id": 251,
      "chunk_index": 1,
      "relevance_score": 0.8227,
      "preview": ". Strong understanding ofweb workflows, APIs, and real-world product testing from a developer’s perspective.Relevant SQA ExperienceManual QA & Web Tes..."
    },
    {
      "type": "document",
      "name": "sqa_5d6c0cd0.pdf",
      "id": 45,
      "chunk_id": 221,
      "chunk_index": 1,
      "relevance_score": 0.8227,
      "preview": ". Strong understanding ofweb workflows, APIs, and real-world product testing from a developer’s perspective.Relevant SQA ExperienceManual QA & Web Tes..."
    },
    {
      "type": "document",
      "name": "sqa_6f5504f0.pdf",
      "id": 49,
      "chunk_id": 252,
      "chunk_index": 2,
      "relevance_score": 0.8096,
      "preview": "Django, Django REST Framework HTML, CSS, JavaScript PostgreSQL, MySQL Git, VS Code Understanding of SDLC & Agile workflowProjects TestedAutoRAG – AI W..."
    },
    {
      "type": "document",
      "name": "sqa_5d6c0cd0.pdf",
      "id": 45,
      "chunk_id": 222,
      "chunk_index": 2,
      "relevance_score": 0.8096,
      "preview": "Django, Django REST Framework HTML, CSS, JavaScript PostgreSQL, MySQL Git, VS Code Understanding of SDLC & Agile workflowProjects TestedAutoRAG – AI W..."
    },
    {
      "type": "document",
      "name": "autoragpdf_d3c40d38.pdf",
      "id": 47,
      "chunk_id": 240,
      "chunk_index": 7,
      "relevance_score": 0.8011,
      "preview": ". Implementation Checklist:o Color picker and logo uploado Store customization in user profileo Apply customization dynamicallyTask 12: Testing & Debu..."
    }
  ],
  "chunks_used": 5,
  "model": "openai/gpt-3.5-turbo"
}
```


### Why This Works

- LLM understands **source boundaries**
- Relevance score improves transparency
- Ordered contexts guide attention
- Enables source attribution

---

## Prompt Design

### System Prompt

- Enforces **context-only answers**
- Blocks external knowledge usage
- Forces honest fallback if answer not found

### User Prompt

```
Based on the following context, please answer the question.

Context:
{retrieved_chunks}

Question: {user_query}

Answer:
```

This structure is **LLM-safe** and minimizes hallucinations.

---

## Security & Isolation

- JWT authentication required
- Chunks filtered by `user_id`
- No cross-user document access
- Prompt never includes other users' data

---

## Error Handling

- Empty retrieval → safe fallback response
- LLM errors caught and logged
- No raw exceptions exposed to client
- Graceful degradation

---

## Performance Characteristics

**Typical timings:**

| Step                      | Time       |
|---------------------------|------------|
| Query embedding           | ~100–200ms |
| Vector search (1k chunks) | ~50–100ms  |
| LLM generation            | 1–3s       |
| **Total**                 | **~1.5–3.5s** |

---

## Testing Strategy

- Unit tests for similarity search
- API tests for valid/invalid queries
- Edge case: no matching chunks
- Permission tests (user isolation)

---

## Out of Scope (Deferred)

The following features are intentionally deferred to **Issue #10**:

- ❌ Conversation persistence
- ❌ Message history storage
- ❌ Streaming responses
- ❌ Feedback & rating system

---

## Definition of Done

- ✅ RAG query API implemented
- ✅ Vector retrieval integrated
- ✅ LLM response grounded in context
- ✅ Sources included in response
- ✅ Secure and authenticated
- ✅ Tested and documented

---

## Outcome

Issue #9 delivers the **core intelligence layer** of AutoRAG — transforming raw document embeddings into **accurate, explainable, and source-backed AI responses**.

This milestone completes the **minimum viable RAG system**

