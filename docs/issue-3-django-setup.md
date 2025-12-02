# Django Backend Setup - Issue #1

## Why Django?

Django was chosen for this project because it provides a robust web framework with built-in ORM for database management, making it easier to handle PostgreSQL interactions. Django REST Framework allows us to build clean APIs for the chatbot widget to communicate with the backend. Additionally, Django's authentication system simplifies user management for our SaaS platform, allowing clients to sign up, log in, and manage their chatbots.

## Why PostgreSQL with pgvector?

PostgreSQL was selected as the database because it is production-ready, scalable, and reliable for handling complex queries. The pgvector extension is critical for our AI-powered chatbot as it enables efficient storage and retrieval of vector embeddings. This allows us to perform semantic search on user-uploaded documents, finding the most relevant information to answer chatbot queries. Without pgvector, implementing RAG (Retrieval-Augmented Generation) would be significantly more complex.

## App Structure: Why Two Apps?

The project is divided into two Django apps for separation of concerns:

- **users app**: Handles all user-related functionality including authentication, registration, user profiles, and dashboard management. This keeps user management isolated and reusable.

- **chatbot app**: Manages the core chatbot functionality including document uploads, embedding generation, vector search, and chat API endpoints. This separation makes the codebase easier to maintain and test.

This modular approach follows Django best practices and makes it easier to scale or modify individual components without affecting the entire system.

## Database Architecture

The database schema is designed around three main entities:
- Users (managed by Django's auth system)
- Documents (PDFs, CSVs uploaded by users)
- Embeddings (vector representations stored in pgvector)

Each user can have multiple documents, and each document generates multiple embedding chunks. The pgvector extension allows fast cosine similarity searches to retrieve relevant chunks when answering user queries.

## Next Steps

After this initial setup, the next tasks include:
- Implementing file upload and parsing functionality
- Building the embedding generation pipeline with OpenAI API
- Creating the chatbot API endpoint for query handling
- Developing the frontend chat widget