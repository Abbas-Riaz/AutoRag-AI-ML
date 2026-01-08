# Issue #12: Store Conversation History for Context

## Overview

This task implements conversation history storage to enable context-aware, multi-turn conversations with the RAG chatbot. Each user interaction is saved to the database, and previous messages are automatically included in LLM prompts to maintain conversation continuity.

**Key Features:**
- Persistent conversation storage in database
- Automatic message history retrieval for context
- Context-aware follow-up questions
- User-isolated conversation logs
- Conversation management (list, view, delete)

**Dependencies:** Issue #9 (RAG Query API)

---

## Database Schema

### Conversation Model

Groups related messages into conversation threads.

**Fields:**
- **user** - Foreign key to User model (owner)
- **title** - Auto-generated from first message (first 100 characters)
- **created_at** - Timestamp when conversation started
- **updated_at** - Timestamp of last message

**Ordering:** Newest conversations first (by updated_at)

### Message Model

Stores individual messages within conversations.

**Fields:**
- **conversation** - Foreign key to parent Conversation
- **role** - Either 'user' (question) or 'assistant' (answer)
- **content** - Full message text
- **chunks_used** - Number of document chunks used (for assistant messages)
- **created_at** - Message timestamp

**Ordering:** Chronological order (oldest first)

**Cascade Behavior:** Deleting a conversation automatically deletes all its messages

---

## Implementation Strategy

### Automatic History Management

When a user sends a message to the chat endpoint:

1. **Check for existing conversation**
   - If conversation_id provided, retrieve existing conversation
   - If not provided, create new conversation with title from query

2. **Build conversation history**
   - Fetch last 10 messages from the conversation
   - Format as alternating user/assistant messages
   - Pass as context to RAG service

3. **Generate answer**
   - RAG service uses conversation history as context
   - LLM can reference previous messages for follow-up questions

4. **Save messages**
   - Save user's question as new Message (role='user')
   - Save assistant's answer as new Message (role='assistant')
   - Update conversation's updated_at timestamp

### Context Window Management

**Last 10 Messages Only:**
- Keeps prompts within token limits
- Maintains most relevant context
- Prevents overwhelming the LLM with too much history
- Balances context quality with performance

**History Format:**
Messages are formatted as role-content pairs where role alternates between 'user' and 'assistant', maintaining conversation flow.

---


## API Endpoint

### Generate RAG Answer

**Endpoint**

```http
POST http://127.0.0.1:8000/chatbot/chat/
```

**Request Body**

```json


{
    "query": " Can i be a good developer?",
}
```

*Note: `conversation_id" is required for context*

**Response**

```json


{
  "status": "success",
  "answer": "Based on the context provided, you have relevant technical skills and experience in Python, Django, Django REST Framework, HTML, CSS, JavaScript, PostgreSQL, MySQL, Git, and VS Code. You have worked on projects involving web development, testing, and AI-powered solutions. Your attention to detail, ability to work independently, and having a developer + tester mindset are strengths that can contribute to being a good developer.",
  "sources": [
    {
      "type": "document",
      "name": "sqa_6f5504f0.pdf",
      "id": 49,
      "chunk_id": 252,
      "chunk_index": 2,
      "relevance_score": 0.8007,
      "preview": "Django, Django REST Framework HTML, CSS, JavaScript PostgreSQL, MySQL Git, VS Code Understanding of SDLC & Agile workflowProjects TestedAutoRAG – AI W..."
    },
    {
      "type": "document",
      "name": "sqa_5d6c0cd0.pdf",
      "id": 45,
      "chunk_id": 222,
      "chunk_index": 2,
      "relevance_score": 0.8007,
      "preview": "Django, Django REST Framework HTML, CSS, JavaScript PostgreSQL, MySQL Git, VS Code Understanding of SDLC & Agile workflowProjects TestedAutoRAG – AI W..."
    },
    {
      "type": "document",
      "name": "cv_5038ce44.pdf",
      "id": 44,
      "chunk_id": 219,
      "chunk_index": 3,
      "relevance_score": 0.7802,
      "preview": ". Adaptable and quick learner . Flexible to learn and practice new technologies along with timeLanguages English (Good) Urdu (Fluent)"
    },
    {
      "type": "document",
      "name": "cv_5038ce44.pdf",
      "id": 44,
      "chunk_id": 217,
      "chunk_index": 1,
      "relevance_score": 0.779,
      "preview": ". Passionate about creating real-world AI-poweredsolutions and advancing full-stack development capabilities.”Education BS Computer Science – 74.6% (3..."
    },
    {
      "type": "document",
      "name": "sqa_6f5504f0.pdf",
      "id": 49,
      "chunk_id": 251,
      "chunk_index": 1,
      "relevance_score": 0.7737,
      "preview": ". Strong understanding ofweb workflows, APIs, and real-world product testing from a developer’s perspective.Relevant SQA ExperienceManual QA & Web Tes..."
    }
  ],
  "chunks_used": 5,
  "model": "openai/gpt-3.5-turbo",
  "conversation_id": 40
}
```
## API Endpoint

### Generate RAG Answer an save coonversation 

**Endpoint**

```http
POST {{base_url}}/chatbot/chat/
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
  "answer": "The combined details from both CVs for Abbas Riaz, the Software Quality Assurance (SQA) Engineer, include:\n- Detail-oriented SQA Engineer with hands-on experience in manual testing of web applications, bug reporting, UI/UX testing, and regression testing.\n- Technical skills in Django, Django REST Framework, HTML, CSS, JavaScript, PostgreSQL, MySQL, Git, VS Code.\n- Understanding of SDLC & Agile workflow.\n- Worked on projects like AutoRAG – AI Web Platform (tested file uploads, chatbot responses, dashboard flows, authentication, permissions, error handling, UI & usability testing) and Fee Management System (tested fee calculations, invoices, payments, reports, forms, PDFs, data accuracy).\n- Educational background: BS Computer Science with 3.37 CGPA from Post Graduate College, Mansehra.\n- Fit for the role due to being able to work independently & remotely, having a strong attention to detail, and possessing a developer + tester mindset.",
  "sources": [
    {
      "type": "document",
      "name": "sqa_6f5504f0.pdf",
      "id": 49,
      "chunk_id": 250,
      "chunk_index": 0,
      "relevance_score": 0.758,
      "preview": "Here is a short, targeted CV customized only for this SQA (Software Quality Assurance)remote role 👇You can copy-paste this into Word/PDF.Abbas Riaz📞 0..."
    },
    {
      "type": "document",
      "name": "sqa_5d6c0cd0.pdf",
      "id": 45,
      "chunk_id": 220,
      "chunk_index": 0,
      "relevance_score": 0.758,
      "preview": "Here is a short, targeted CV customized only for this SQA (Software Quality Assurance)remote role 👇You can copy-paste this into Word/PDF.Abbas Riaz📞 0..."
    },
    {
      "type": "document",
      "name": "sqa_6f5504f0.pdf",
      "id": 49,
      "chunk_id": 252,
      "chunk_index": 2,
      "relevance_score": 0.7332,
      "preview": "Django, Django REST Framework HTML, CSS, JavaScript PostgreSQL, MySQL Git, VS Code Understanding of SDLC & Agile workflowProjects TestedAutoRAG – AI W..."
    },
    {
      "type": "document",
      "name": "sqa_5d6c0cd0.pdf",
      "id": 45,
      "chunk_id": 222,
      "chunk_index": 2,
      "relevance_score": 0.7332,
      "preview": "Django, Django REST Framework HTML, CSS, JavaScript PostgreSQL, MySQL Git, VS Code Understanding of SDLC & Agile workflowProjects TestedAutoRAG – AI W..."
    },
    {
      "type": "document",
      "name": "git-cheat-sheet-education_d1b261fb.pdf",
      "id": 48,
      "chunk_id": 246,
      "chunk_index": 3,
      "relevance_score": 0.7326,
      "preview": ". Discounts available for other educational uses.INSPECT & COMPARE SHARE & UPDATEExamining logs, diffs and object information Retrieving updates from ..."
    }
  ],
  "chunks_used": 5,
  "model": "openai/gpt-3.5-turbo",
  "conversation_id": 37
}
```
**checking the api point save history or not**



Creates a new message or continues existing conversation.

**Request Parameters:**
- `query` (required) - User's question
- `conversation_id` (optional) - ID of existing conversation to continue
- `save_conversation` (optional, default: true) - Whether to save to database
- `document_id` (optional) - Filter search to specific document

**Response:**
- `status` - Success or error
- `answer` - LLM-generated response
- `sources` - List of relevant document chunks used
- `chunks_used` - Number of chunks used
- `conversation_id` - ID of the conversation (for follow-ups)

### GET /chatbot/conversations/

Lists all conversations for the authenticated user.

**Response:**
- `status` - Success or error
- `count` - Total number of conversations
- `conversations` - Array of conversation objects with:
  - id, title, created_at, updated_at, message_count

### GET /chatbot/conversations/{id}/

Retrieves full conversation with all messages.

**Response:**
- `status` - Success 
- `conversation` - Full conversation object including:
  - All messages in chronological order
  - Message metadata (role, content, chunks_used, timestamps)

### DELETE /chatbot/conversations/{id}/

Deletes a conversation and all its messages.

**Response:**
- `status` - Success 

---

## How Conversation Context Works

### Without Conversation History

**Scenario:** User asks follow-up question without context
- User: "Do I need the receipt?"
- LLM: "I don't have enough context. What are you referring to?"

**Problem:** LLM has no memory of previous conversation, cannot understand context.

### With Conversation History

**Scenario:** Same question but with history maintained
- Previous Context:
  - User: "What is your return policy?"
  - Assistant: "Returns are allowed within 30 days with proof of purchase."
- Current Question:
  - User: "Do I need the receipt?"
- LLM Response: "Yes, you need the receipt as proof of purchase for returns."

**Benefit:** LLM can reference previous context to provide accurate, contextual follow-up answers.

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

## Conversation Flow

### Starting New Conversation

1. User asks first question without conversation_id
2. System creates new Conversation record
3. Title is set to first 100 characters of query
4. User message saved
5. RAG generates answer (no history context)
6. Assistant message saved
7. conversation_id returned to client

### Continuing Conversation

1. User asks follow-up with conversation_id
2. System retrieves existing conversation
3. Fetches last 10 messages as context
4. User message saved
5. RAG generates answer (with history context)
6. Assistant message saved
7. Same conversation_id returned

---

## Security & Privacy

### User Isolation

**Enforcement:**
- All database queries filter by authenticated user
- Users can only access their own conversations
- Attempting to access another user's conversation returns 404
- No cross-user data leakage possible

**Database Level:**
- Foreign key relationships enforce ownership
- Filter applied: Conversation.objects.filter(user=request.user)

### Cascade Deletion

**Automatic Cleanup:**
- Deleting conversation removes all associated messages
- Maintains database integrity
- Prevents orphaned message records

---

## Performance Optimization

### Message Limit Strategy

**10-Message Context Window:**
- Prevents token limit overflow in LLM prompts
- Reduces API response time
- Keeps context focused and relevant
- Typical conversations stay within limits

### Database Indexing

**Optimized Queries:**
- Conversation table indexed on updated_at for fast listing
- Message table indexed on created_at for chronological retrieval
- User foreign key indexed for isolation queries

**Efficient Retrieval:**
- Prefetch related messages when fetching conversations
- Single database query for conversation + messages
- Reduces N+1 query problems

---

## Use Cases

### Customer Support Bot

**Scenario:** User asking multiple related questions
- "What are your business hours?"
- "Do you have weekend support?"
- "Can I schedule a callback?"

Each follow-up understands previous context without repeating information.

### Document Q&A

**Scenario:** User exploring document content
- "What is the main topic of this document?"
- "Can you explain section 3 in detail?"
- "How does this relate to what you said earlier?"

LLM maintains understanding of document and previous explanations.

### Multi-Step Troubleshooting

**Scenario:** Technical support conversation
- "My product isn't working"
- "I already tried restarting"
- "Yes, the light is on"

Assistant remembers troubleshooting steps already attempted.

---

## Migration Process

1. **Create Models:** Define Conversation and Message models in Django
2. **Generate Migration:** Run makemigrations command
3. **Apply Migration:** Run migrate command to create database tables
4. **Verify Schema:** Check database for new tables
5. **Test Relationships:** Verify foreign keys and cascade behavior

---

## Testing Strategy

**Model Tests:**
- Create conversations and verify ownership
- Create messages and verify relationships
- Test cascade deletion behavior
- Verify ordering (conversations by updated_at, messages by created_at)

**API Tests:**
- Test conversation creation on first message
- Test conversation continuation with history
- Test listing conversations (user isolation)
- Test retrieving conversation detail
- Test deleting conversations
- Test authentication requirements

**Integration Tests:**
- Test complete flow: create → continue → retrieve → delete
- Verify history context is used in LLM prompts
- Test multi-user scenarios (isolation)

---

## Future Enhancements

**Phase 2 Features:**
- Export conversation as PDF or text file
- Search within conversation history
- Conversation tags and categories
- Share conversations with team members (with permissions)
- Archive old conversations (soft delete)
- Auto-generate conversation summaries using LLM
- Conversation templates for common scenarios
- Analytics: most common questions, conversation length metrics

---

## Definition of Done

- ✅ Conversation model created with all fields
- ✅ Message model created with all fields
- ✅ Database migrations applied successfully
- ✅ Chat endpoint automatically saves messages
- ✅ Previous messages included in LLM context
- ✅ List conversations endpoint implemented
- ✅ Get conversation detail endpoint implemented
- ✅ Delete conversation endpoint implemented
- ✅ User isolation enforced on all endpoints
- ✅ Cascade deletion working correctly
- ✅ API authentication required
- ✅ Tests written and passing
- ✅ Documentation complete

---

**Task Owner:** Abbas Riaz  
**Status:** Complete ✅  
**Dependencies:** Issue #9 (RAG Query API)  
**Related Issues:** Issue #10 (Chat Widget - will use these endpoints)  
**Last Updated:** January 9, 2025