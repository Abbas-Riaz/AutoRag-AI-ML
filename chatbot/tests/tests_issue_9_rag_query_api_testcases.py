"""
ESSENTIAL TESTS for Issue #9: Combine Retrieval + LLM
- Uses /chatbot/ as base URL
- 10 critical test cases only
- Focus: RAG core logic + API contract
"""

from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework import status
from chatbot.models import UploadedDocument, DocumentChunk
from chatbot.services.rag_service import RAGService
from unittest.mock import patch, Mock


class EssentialRAGServiceTests(TestCase):
    """Core RAG service logic tests"""

    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser", password="testpass123"
        )
        self.service = RAGService()

    def test_rag_service_initializes_with_llm_config(self):
        self.assertIsNotNone(self.service.client)
        self.assertEqual(self.service.top_chunks, 5)

    @patch("openai.OpenAI")
    @patch("chatbot.services.vector_search.VectorSearchService.similarity_search")
    def test_generates_answer_with_retrieved_context(self, mock_search, mock_openai):
        doc = UploadedDocument.objects.create(
            user=self.user, file_name="policy.pdf", file_type="pdf", file_size=1000
        )
        chunk = DocumentChunk.objects.create(
            document=doc,
            user=self.user,
            chunk_text="30-day return policy.",
            chunk_index=0,
            embedding=[0.1] * 1536,
        )
        mock_search.return_value = [(chunk, 0.95)]
        mock_openai.return_value.chat.completions.create.return_value = Mock(
            choices=[Mock(message=Mock(content="You have 30 days to return items."))]
        )

        result = self.service.generate_answer(
            "What is the return policy?", self.user.id
        )

        self.assertIn("answer", result)
        self.assertEqual(result["chunks_used"], 1)

    @patch("chatbot.services.vector_search.VectorSearchService.similarity_search")
    def test_handles_no_relevant_chunks_gracefully(self, mock_search):
        mock_search.return_value = []
        result = self.service.generate_answer("Random question", self.user.id)
        self.assertIn("couldn't find", result["answer"].lower())

    def test_builds_proper_context_string(self):
        doc = UploadedDocument.objects.create(user=self.user, file_name="test.pdf")
        chunk = DocumentChunk.objects.create(
            document=doc, user=self.user, chunk_text="Info"
        )
        context = self.service._build_context([(chunk, 0.9)])
        self.assertIn("test.pdf", context)
        self.assertIn("Info", context)


class EssentialRAGAPITests(TestCase):
    """Critical RAG API endpoint tests"""

    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser", password="testpass123"
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_requires_authentication(self):
        self.client.force_authenticate(user=None)
        response = self.client.post("/chatbot/chat/", {"query": "test"})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_validates_query_is_provided(self):
        response = self.client.post("/chatbot/chat/", {})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    @patch("chatbot.services.rag_service.RAGService.generate_answer")
    def test_successful_query_returns_answer_and_sources(self, mock_generate):
        mock_generate.return_value = {
            "answer": "Test answer",
            "sources": [],
            "chunks_used": 0,
        }
        response = self.client.post("/chatbot/chat/", {"query": "Test?"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "success")
        self.assertIn("answer", response.data)

    @patch("chatbot.services.rag_service.RAGService.generate_answer")
    def test_routes_document_id_to_rag_service(self, mock_generate):
        doc = UploadedDocument.objects.create(user=self.user, file_name="doc.pdf")
        mock_generate.return_value = {"answer": "OK", "sources": [], "chunks_used": 0}
        self.client.post("/chatbot/chat/", {"query": "Q", "document_id": doc.id})
        called_doc_id = mock_generate.call_args.kwargs.get("document_id")
        self.assertEqual(called_doc_id, doc.id)

    def test_user_isolation_enforced(self):
        other_user = User.objects.create_user(username="other", password="pass")
        other_doc = UploadedDocument.objects.create(
            user=other_user, file_name="secret.pdf"
        )
        DocumentChunk.objects.create(
            document=other_doc, user=other_user, chunk_text="Secret"
        )

        with patch(
            "chatbot.services.rag_service.RAGService.generate_answer"
        ) as mock_gen:
            mock_gen.return_value = {"answer": "OK", "sources": [], "chunks_used": 0}
            self.client.post("/chatbot/chat/", {"query": "What's secret?"})

            self.assertEqual(mock_gen.call_args.kwargs["user_id"], self.user.id)

    def test_chat_endpoint_exists_at_correct_path(self):
        # Basic smoke test — ensures URL routing works
        response = self.client.options("/chatbot/chat/")
        self.assertIn(response.status_code, [200, 405])  # OPTIONS or 405 is fine
