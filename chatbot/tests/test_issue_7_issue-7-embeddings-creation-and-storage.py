"""
Comprehensive test suite for Task 05: Generate Embeddings and Store in pgvector
Tests embedding generation, vector storage, and similarity search
"""

from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework import status
from chatbot.models import UploadedDocument, DocumentChunk, ScrapedURL
from chatbot.services.embedding_service import EmbeddingService
from chatbot.services.vector_search import VectorSearchService
from unittest.mock import patch, Mock
import tempfile
import os


# ============================================================================
# EMBEDDING SERVICE TESTS
# ============================================================================


class EmbeddingServiceTest(TestCase):
    """Test embedding generation functionality"""

    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            username="testuser", password="testpass123"
        )
        self.service = EmbeddingService()

    def test_embedding_service_initialization(self):
        """Test EmbeddingService can be instantiated"""
        self.assertIsNotNone(self.service)
        self.assertIsNotNone(self.service.client)
        self.assertEqual(self.service.batch_size, 10)
        self.assertEqual(self.service.model_name, "text-embedding-ada-002")

    @patch("openai.OpenAI")
    def test_generate_embedding_for_query(self, mock_openai):
        """Test generating embedding for single query"""
        # Mock OpenAI response
        mock_response = Mock()
        mock_response.data = [Mock(embedding=[0.1] * 1536)]
        mock_openai.return_value.embeddings.create.return_value = mock_response

        service = EmbeddingService()
        vector = service.generate_embedding_for_query("test query")

        self.assertIsNotNone(vector)
        self.assertEqual(len(vector), 1536)

    @patch("openai.OpenAI")
    def test_generate_embeddings_for_chunks(self, mock_openai):
        """Test batch embedding generation"""
        # Create test chunks
        doc = UploadedDocument.objects.create(
            user=self.user,
            file="test.pdf",
            file_name="test.pdf",
            file_type="pdf",
            file_size=1000,
            is_processed=True,
        )

        chunks = []
        for i in range(3):
            chunk = DocumentChunk.objects.create(
                document=doc,
                user=self.user,
                chunk_text=f"Test chunk {i}",
                chunk_index=i,
                token_count=50,
            )
            chunks.append(chunk)

        # Mock OpenAI response
        mock_response = Mock()
        mock_response.data = [Mock(embedding=[0.1] * 1536) for _ in range(3)]
        mock_openai.return_value.embeddings.create.return_value = mock_response

        service = EmbeddingService()
        count = service.generate_embeddings_for_chunks(chunks)

        self.assertEqual(count, 3)

        # Verify embeddings stored
        for chunk in chunks:
            chunk.refresh_from_db()
            self.assertIsNotNone(chunk.embedding)
            self.assertEqual(len(chunk.embedding), 1536)

    def test_embed_document_with_no_chunks(self):
        """Test embedding document that has no chunks"""
        doc = UploadedDocument.objects.create(
            user=self.user,
            file="empty.pdf",
            file_name="empty.pdf",
            file_type="pdf",
            file_size=100,
            is_processed=True,
        )

        service = EmbeddingService()
        result = service.embed_document(doc.id)

        # Should return True (no chunks to embed is success)
        self.assertTrue(result)

    @patch("openai.OpenAI")
    def test_embed_document_success(self, mock_openai):
        """Test successful document embedding"""
        # Create document with chunks
        doc = UploadedDocument.objects.create(
            user=self.user,
            file="test.pdf",
            file_name="test.pdf",
            file_type="pdf",
            file_size=1000,
            is_processed=True,
        )

        for i in range(3):
            DocumentChunk.objects.create(
                document=doc,
                user=self.user,
                chunk_text=f"Chunk {i}",
                chunk_index=i,
                token_count=50,
            )

        # Mock OpenAI response
        mock_response = Mock()
        mock_response.data = [Mock(embedding=[0.1] * 1536) for _ in range(3)]
        mock_openai.return_value.embeddings.create.return_value = mock_response

        service = EmbeddingService()
        result = service.embed_document(doc.id)

        self.assertTrue(result)

        # Verify all chunks have embeddings
        embedded_count = doc.chunks.filter(embedding__isnull=False).count()
        self.assertEqual(embedded_count, 3)


# ============================================================================
# VECTOR SEARCH TESTS
# ============================================================================


class VectorSearchServiceTest(TestCase):
    """Test vector similarity search functionality"""

    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            username="testuser", password="testpass123"
        )
        self.service = VectorSearchService()

    def test_vector_search_service_initialization(self):
        """Test VectorSearchService can be instantiated"""
        self.assertIsNotNone(self.service)
        self.assertIsNotNone(self.service.embedding_service)

    def test_cosine_similarity_calculation(self):
        """Test cosine similarity function"""
        vec1 = [1.0, 0.0, 0.0]
        vec2 = [1.0, 0.0, 0.0]

        similarity = self.service.cosine_similarity(vec1, vec2)

        # Identical vectors should have similarity of 1.0
        self.assertAlmostEqual(similarity, 1.0, places=5)

    def test_cosine_similarity_orthogonal(self):
        """Test cosine similarity for orthogonal vectors"""
        vec1 = [1.0, 0.0, 0.0]
        vec2 = [0.0, 1.0, 0.0]

        similarity = self.service.cosine_similarity(vec1, vec2)

        # Orthogonal vectors should have similarity of 0.0
        self.assertAlmostEqual(similarity, 0.0, places=5)

    @patch.object(EmbeddingService, "generate_embedding_for_query")
    def test_similarity_search_with_results(self, mock_generate):
        """Test similarity search returns results"""
        # Create chunks with embeddings
        doc = UploadedDocument.objects.create(
            user=self.user,
            file="test.pdf",
            file_name="test.pdf",
            file_type="pdf",
            file_size=1000,
            is_processed=True,
        )

        # Create chunks with different embeddings
        chunk1 = DocumentChunk.objects.create(
            document=doc,
            user=self.user,
            chunk_text="Python programming",
            chunk_index=0,
            token_count=50,
            embedding=[1.0, 0.0] + [0.0] * 1534,
        )

        chunk2 = DocumentChunk.objects.create(
            document=doc,
            user=self.user,
            chunk_text="Java programming",
            chunk_index=1,
            token_count=50,
            embedding=[0.9, 0.1] + [0.0] * 1534,
        )

        # Mock query embedding
        mock_generate.return_value = [1.0, 0.0] + [0.0] * 1534

        # Perform search
        results = self.service.similarity_search(
            query="Python code", user_id=self.user.id, top_k=2
        )

        # Should return results
        self.assertGreater(len(results), 0)

        # First result should be chunk1 (more similar)
        first_chunk, first_score = results[0]
        self.assertEqual(first_chunk.id, chunk1.id)

    @patch.object(EmbeddingService, "generate_embedding_for_query")
    def test_similarity_search_respects_user_filter(self, mock_generate):
        """Test search only returns current user's chunks"""
        # Create another user with chunks
        other_user = User.objects.create_user(username="otheruser", password="pass123")

        other_doc = UploadedDocument.objects.create(
            user=other_user,
            file="other.pdf",
            file_name="other.pdf",
            file_type="pdf",
            file_size=1000,
            is_processed=True,
        )

        DocumentChunk.objects.create(
            document=other_doc,
            user=other_user,
            chunk_text="Other user's chunk",
            chunk_index=0,
            token_count=50,
            embedding=[1.0] + [0.0] * 1535,
        )

        # Mock query embedding
        mock_generate.return_value = [1.0] + [0.0] * 1535

        # Search as first user
        results = self.service.similarity_search(
            query="test", user_id=self.user.id, top_k=5
        )

        # Should return no results (user has no chunks)
        self.assertEqual(len(results), 0)

    def test_find_similar_chunks(self):
        """Test finding similar chunks to a reference chunk"""
        doc = UploadedDocument.objects.create(
            user=self.user,
            file="test.pdf",
            file_name="test.pdf",
            file_type="pdf",
            file_size=1000,
            is_processed=True,
        )

        # Create reference chunk
        ref_chunk = DocumentChunk.objects.create(
            document=doc,
            user=self.user,
            chunk_text="Reference text",
            chunk_index=0,
            token_count=50,
            embedding=[1.0, 0.0] + [0.0] * 1534,
        )

        # Create similar chunk
        similar_chunk = DocumentChunk.objects.create(
            document=doc,
            user=self.user,
            chunk_text="Similar text",
            chunk_index=1,
            token_count=50,
            embedding=[0.9, 0.1] + [0.0] * 1534,
        )

        # Find similar chunks
        results = self.service.find_similar_chunks(chunk_id=ref_chunk.id, top_k=1)

        # Should find the similar chunk
        self.assertEqual(len(results), 1)
        found_chunk, score = results[0]
        self.assertEqual(found_chunk.id, similar_chunk.id)


# ============================================================================
# API ENDPOINT TESTS
# ============================================================================


class EmbeddingAPITest(TestCase):
    """Test embedding generation API endpoints"""

    def setUp(self):
        """Set up test client and authenticate"""
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="testuser", password="testpass123"
        )

        # Get JWT token
        response = self.client.post(
            "/api/auth/login/", {"username": "testuser", "password": "testpass123"}
        )
        self.token = response.data.get("access")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.token}")

    @patch.object(EmbeddingService, "embed_document")
    def test_generate_embeddings_endpoint(self, mock_embed):
        """Test manual embedding generation endpoint"""
        mock_embed.return_value = True

        # Create document with chunks
        doc = UploadedDocument.objects.create(
            user=self.user,
            file="test.pdf",
            file_name="test.pdf",
            file_type="pdf",
            file_size=1000,
            is_processed=True,
        )

        DocumentChunk.objects.create(
            document=doc,
            user=self.user,
            chunk_text="Test chunk",
            chunk_index=0,
            token_count=50,
        )

        response = self.client.post(f"/api/embeddings/document/{doc.id}/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "success")

    def test_generate_embeddings_no_chunks(self):
        """Test embedding generation for document with no chunks"""
        doc = UploadedDocument.objects.create(
            user=self.user,
            file="empty.pdf",
            file_name="empty.pdf",
            file_type="pdf",
            file_size=100,
            is_processed=True,
        )

        response = self.client.post(f"/api/embeddings/document/{doc.id}/")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("no chunks", response.data["message"].lower())

    def test_embedding_status_endpoint(self):
        """Test embedding status statistics endpoint"""
        # Create chunks (some with embeddings, some without)
        doc = UploadedDocument.objects.create(
            user=self.user,
            file="test.pdf",
            file_name="test.pdf",
            file_type="pdf",
            file_size=1000,
            is_processed=True,
        )

        DocumentChunk.objects.create(
            document=doc,
            user=self.user,
            chunk_text="Embedded chunk",
            chunk_index=0,
            token_count=50,
            embedding=[0.1] * 1536,
        )

        DocumentChunk.objects.create(
            document=doc,
            user=self.user,
            chunk_text="Not embedded chunk",
            chunk_index=1,
            token_count=50,
        )

        response = self.client.get("/api/embeddings/status/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["total_chunks"], 2)
        self.assertEqual(response.data["data"]["embedded_chunks"], 1)
        self.assertEqual(response.data["data"]["pending_chunks"], 1)

    @patch.object(VectorSearchService, "similarity_search")
    def test_vector_search_endpoint(self, mock_search):
        """Test vector search API endpoint"""
        # Create chunk
        doc = UploadedDocument.objects.create(
            user=self.user,
            file="test.pdf",
            file_name="test.pdf",
            file_type="pdf",
            file_size=1000,
            is_processed=True,
        )

        chunk = DocumentChunk.objects.create(
            document=doc,
            user=self.user,
            chunk_text="Test content",
            chunk_index=0,
            token_count=50,
            embedding=[0.1] * 1536,
        )

        # Mock search results
        mock_search.return_value = [(chunk, 0.95)]

        response = self.client.post("/api/search/", {"query": "test query", "top_k": 5})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "success")
        self.assertEqual(response.data["results_count"], 1)
        self.assertIn("results", response.data)

    def test_vector_search_without_query(self):
        """Test search endpoint requires query parameter"""
        response = self.client.post("/api/search/", {"top_k": 5})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("required", response.data["message"].lower())

    def test_vector_search_without_authentication(self):
        """Test search endpoint requires authentication"""
        self.client.credentials()  # Remove token

        response = self.client.post("/api/search/", {"query": "test"})

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


# ============================================================================
# INTEGRATION TESTS
# ============================================================================


class EmbeddingIntegrationTest(TestCase):
    """Test complete embedding workflow"""

    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            username="testuser", password="testpass123"
        )

    @patch("openai.OpenAI")
    def test_complete_embedding_workflow(self, mock_openai):
        """Test document upload → chunk → embed → search workflow"""
        # Mock OpenAI responses
        mock_response = Mock()
        mock_response.data = [Mock(embedding=[0.1] * 1536)]
        mock_openai.return_value.embeddings.create.return_value = mock_response

        # Create document
        doc = UploadedDocument.objects.create(
            user=self.user,
            file="test.pdf",
            file_name="test.pdf",
            file_type="pdf",
            file_size=1000,
            is_processed=True,
        )

        # Create chunks
        chunk = DocumentChunk.objects.create(
            document=doc,
            user=self.user,
            chunk_text="Python is a programming language",
            chunk_index=0,
            token_count=50,
        )

        # Generate embeddings
        service = EmbeddingService()
        service.embed_document(doc.id)

        # Verify embedding stored
        chunk.refresh_from_db()
        self.assertIsNotNone(chunk.embedding)
        self.assertEqual(len(chunk.embedding), 1536)

        # Perform search
        search_service = VectorSearchService()
        results = search_service.similarity_search(
            query="Python programming", user_id=self.user.id, top_k=1
        )

        # Should find the chunk
        self.assertEqual(len(results), 1)
        found_chunk, score = results[0]
        self.assertEqual(found_chunk.id, chunk.id)


# ============================================================================
# MODEL TESTS
# ============================================================================


class DocumentChunkModelTest(TestCase):
    """Test DocumentChunk model with embedding field"""

    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            username="testuser", password="testpass123"
        )

    def test_chunk_can_store_embedding(self):
        """Test embedding field can store vector"""
        doc = UploadedDocument.objects.create(
            user=self.user,
            file="test.pdf",
            file_name="test.pdf",
            file_type="pdf",
            file_size=1000,
            is_processed=True,
        )

        # Create chunk with embedding
        embedding_vector = [0.1] * 1536
        chunk = DocumentChunk.objects.create(
            document=doc,
            user=self.user,
            chunk_text="Test",
            chunk_index=0,
            token_count=50,
            embedding=embedding_vector,
            embedding_model="text-embedding-ada-002",
        )

        # Retrieve and verify
        saved_chunk = DocumentChunk.objects.get(id=chunk.id)
        self.assertEqual(len(saved_chunk.embedding), 1536)
        self.assertEqual(saved_chunk.embedding_model, "text-embedding-ada-002")

    def test_chunk_without_embedding(self):
        """Test chunk can exist without embedding"""
        doc = UploadedDocument.objects.create(
            user=self.user,
            file="test.pdf",
            file_name="test.pdf",
            file_type="pdf",
            file_size=1000,
            is_processed=True,
        )

        chunk = DocumentChunk.objects.create(
            document=doc,
            user=self.user,
            chunk_text="Test",
            chunk_index=0,
            token_count=50,
        )

        self.assertIsNone(chunk.embedding)
