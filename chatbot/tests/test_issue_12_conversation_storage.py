"""
ESSENTIAL TESTS for Issue #12: RAG Chat + Conversation Storage
- Tests RAG generation, conversation history saving, and context usage
- Uses DRF APIClient with JWT auth
- Matches your project's URL structure: /chatbot/chat/
- Includes stream endpoint test
"""

from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework import status
from chatbot.models import UploadedDocument, DocumentChunk, Conversation, Message
from unittest.mock import patch, Mock
import json
from unittest.mock import patch


class RAGChatViewTests(TestCase):
    """Test RAG chat endpoint with conversation storage"""

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="testuser", email="test@example.com", password="TestPass123"
        )
        # Login to get token
        login_response = self.client.post(
            "/login/", {"username": "testuser", "password": "TestPass123"}
        )
        self.access_token = login_response.data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access_token}")

    def create_test_document_with_chunks(self):
        """Helper to create a document with embedded chunks"""
        doc = UploadedDocument.objects.create(
            user=self.user,
            file_name="policy.pdf",
            file_type="pdf",
            file_size=1000,
            is_processed=True,
        )
        # Create chunks with dummy embeddings
        DocumentChunk.objects.create(
            document=doc,
            user=self.user,
            chunk_text="Return policy: 30 days for full refund.",
            chunk_index=0,
            token_count=10,
            embedding=[0.1] * 1536,
        )
        DocumentChunk.objects.create(
            document=doc,
            user=self.user,
            chunk_text="Contact support for any return issues.",
            chunk_index=1,
            token_count=8,
            embedding=[0.12] * 1536,
        )
        return doc

    @patch("chatbot.services.rag_service.RAGService.generate_answer")
    def test_successful_rag_query_creates_conversation(self, mock_generate):
        """Test that a new RAG query creates a conversation with messages"""
        # Mock LLM response
        mock_generate.return_value = {
            "answer": "You can return items within 30 days.",
            "sources": [],
            "chunks_used": 2,
            "model": "openai/gpt-3.5-turbo",
        }

        response = self.client.post(
            "/chatbot/chat/",
            {"query": "What is the return policy?", "save_conversation": True},
        )

        # Assertions
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "success")
        self.assertIn("answer", response.data)
        self.assertIn("conversation_id", response.data)

        # Verify conversation and messages were saved
        conversation_id = response.data["conversation_id"]
        conversation = Conversation.objects.get(id=conversation_id)
        self.assertEqual(conversation.user, self.user)
        self.assertIn("return policy", conversation.title.lower())

        messages = Message.objects.filter(conversation=conversation)
        self.assertEqual(messages.count(), 2)
        user_msg = messages.get(role="user")
        assistant_msg = messages.get(role="assistant")
        self.assertEqual(user_msg.content, "What is the return policy?")
        self.assertEqual(assistant_msg.content, "You can return items within 30 days.")
        self.assertEqual(assistant_msg.chunks_used, 2)

    @patch("chatbot.services.rag_service.RAGService.generate_answer")
    def test_rag_query_without_saving_conversation(self, mock_generate):
        """Test RAG query with save_conversation=False doesn't create conversation"""
        mock_generate.return_value = {
            "answer": "Short answer.",
            "sources": [],
            "chunks_used": 1,
            "model": "openai/gpt-3.5-turbo",
        }

        response = self.client.post(
            "/chatbot/chat/", {"query": "Short question?", "save_conversation": False}
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertNotIn("conversation_id", response.data)

        # No new conversation should be created
        self.assertEqual(Conversation.objects.filter(user=self.user).count(), 0)

    @patch("chatbot.services.rag_service.RAGService.generate_answer")
    def test_rag_query_uses_existing_conversation(self, mock_generate):
        """Test continuing an existing conversation"""
        mock_generate.return_value = {
            "answer": "Follow-up answer.",
            "sources": [],
            "chunks_used": 1,
            "model": "openai/gpt-3.5-turbo",
        }

        # Create initial conversation
        conv = Conversation.objects.create(user=self.user, title="Initial")
        Message.objects.create(
            conversation=conv, role="user", content="Initial question"
        )
        Message.objects.create(
            conversation=conv, role="assistant", content="Initial answer", chunks_used=1
        )

        # Continue the conversation
        response = self.client.post(
            "/chatbot/chat/",
            {
                "query": "Follow-up question?",
                "conversation_id": conv.id,
                "save_conversation": True,
            },
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["conversation_id"], conv.id)

        # Should have 4 messages now
        messages = Message.objects.filter(conversation=conv)
        self.assertEqual(messages.count(), 4)

    def test_rag_query_requires_authentication(self):
        """Test unauthenticated access is blocked"""
        self.client.credentials()  # Remove auth
        response = self.client.post("/chatbot/chat/", {"query": "test"})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_rag_query_requires_valid_query(self):
        """Test empty query is rejected"""
        response = self.client.post("/chatbot/chat/", {})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("query", response.data["errors"])

    def test_conversations_list_endpoint(self):
        """Test GET /chatbot/conversations/ returns user's conversations"""
        # Create 2 conversations
        conv1 = Conversation.objects.create(user=self.user, title="Conv 1")
        conv2 = Conversation.objects.create(user=self.user, title="Conv 2")
        # Create messages
        Message.objects.create(conversation=conv1, role="user", content="Q1")
        Message.objects.create(
            conversation=conv1, role="assistant", content="A1", chunks_used=1
        )
        Message.objects.create(conversation=conv2, role="user", content="Q2")

        response = self.client.get("/chatbot/conversations/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)
        conversations = response.data["conversations"]
        self.assertEqual(conversations[0]["title"], "Conv 2")  # Most recent first
        self.assertEqual(conversations[0]["message_count"], 1)
        self.assertEqual(conversations[1]["message_count"], 2)

    def test_conversation_detail_endpoint(self):
        """Test GET /chatbot/conversations/<id>/ returns full conversation"""
        conv = Conversation.objects.create(user=self.user, title="Detail Test")
        msg1 = Message.objects.create(conversation=conv, role="user", content="Hello")
        msg2 = Message.objects.create(
            conversation=conv, role="assistant", content="Hi!", chunks_used=2
        )

        response = self.client.get(f"/chatbot/conversations/{conv.id}/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        conv_data = response.data["conversation"]
        self.assertEqual(conv_data["title"], "Detail Test")
        self.assertEqual(len(conv_data["messages"]), 2)
        self.assertEqual(conv_data["messages"][0]["content"], "Hello")
        self.assertEqual(conv_data["messages"][1]["content"], "Hi!")
        self.assertEqual(conv_data["messages"][1]["chunks_used"], 2)

    def test_delete_conversation(self):
        """Test DELETE /chatbot/conversations/<id>/ removes conversation"""
        conv = Conversation.objects.create(user=self.user, title="To Delete")
        Message.objects.create(conversation=conv, role="user", content="Test")

        response = self.client.delete(f"/chatbot/conversations/{conv.id}/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(Conversation.objects.filter(id=conv.id).exists())
        self.assertEqual(Message.objects.count(), 0)

    def test_cannot_access_other_users_conversation(self):
        """Test user isolation on conversations"""
        other_user = User.objects.create_user(username="other", password="pass123")
        other_conv = Conversation.objects.create(user=other_user, title="Other")
        Message.objects.create(
            conversation=other_conv, role="user", content="Other's msg"
        )

        # Try to access other user's conversation
        response = self.client.get(f"/chatbot/conversations/{other_conv.id}/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        response = self.client.delete(f"/chatbot/conversations/{other_conv.id}/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    @patch("chatbot.services.rag_service.RAGService.generate_streaming_answer")
    def test_streaming_chat_endpoint(self, mock_stream):
        """Test streaming endpoint returns SSE format"""
        mock_stream.return_value = iter(["Hello", " world!"])

        response = self.client.post("/chatbot/chat/stream/", {"query": "Stream test"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response["Content-Type"], "text/event-stream")

        # Read streaming response
        content = b"".join(response.streaming_content)
        lines = content.decode().strip().split("\n")
        self.assertEqual(len(lines), 2)
        self.assertTrue(lines[0].startswith('data: {"chunk": "Hello"}'))
        self.assertTrue(lines[1].startswith('data: {"chunk": " world!"}'))

    def test_user_isolation_in_rag_search(self):
        """Test RAG only searches user's own documents"""
        # Create document for current user
        self.create_test_document_with_chunks()

        # Create document for another user
        other_user = User.objects.create_user(username="user2", password="pass123")
        other_doc = UploadedDocument.objects.create(
            user=other_user,
            file_name="secret.pdf",
            file_type="pdf",
            file_size=1000,
            is_processed=True,
        )
        DocumentChunk.objects.create(
            document=other_doc,
            user=other_user,
            chunk_text="Secret information",
            chunk_index=0,
            token_count=5,
            embedding=[0.5] * 1536,
        )

        with patch(
            "chatbot.services.rag_service.RAGService.generate_answer"
        ) as mock_gen:
            mock_gen.return_value = {
                "answer": "Answer based on user's docs",
                "sources": [],
                "chunks_used": 1,
            }
            self.client.post("/chatbot/chat/", {"query": "Any info?"})

            # Verify RAG was called with current user's ID
            call_args = mock_gen.call_args
            self.assertEqual(call_args.kwargs["user_id"], self.user.id)


class RAGEdgeCaseTests(TestCase):
    """Test edge cases and critical bug scenarios for RAG API"""

    def setUp(self):
        """Set up test data"""
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="testuser", password="testpass123"
        )
        self.client.force_authenticate(user=self.user)

    def test_first_message_without_conversation_id(self):
        """Critical test: First message without conversation_id should work"""
        # Mock RAG response
        mock_response = {
            "answer": "Test answer",
            "sources": [],
            "chunks_used": 0,
            "model": "openai/gpt-3.5-turbo",
        }

        with patch(
            "chatbot.services.rag_service.RAGService.generate_answer"
        ) as mock_generate:
            mock_generate.return_value = mock_response

            # Test WITHOUT conversation_id (critical scenario)
            response = self.client.post(
                "/chatbot/chat/",
                {"query": "First message question", "save_conversation": True},
            )

            # Should succeed
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(response.data["status"], "success")

            # Should create new conversation
            self.assertEqual(Conversation.objects.filter(user=self.user).count(), 1)

            # Should save both messages
            conversation = Conversation.objects.first()
            self.assertEqual(conversation.messages.count(), 2)

            # Verify conversation_history was None (not undefined)
            mock_generate.assert_called_once()
            call_kwargs = mock_generate.call_args.kwargs
            self.assertIsNone(call_kwargs.get("conversation_history"))

    def test_message_with_invalid_conversation_id(self):
        """Test with invalid conversation_id (should create new conversation)"""
        invalid_id = 99999

        with patch(
            "chatbot.services.rag_service.RAGService.generate_answer"
        ) as mock_generate:
            mock_generate.return_value = {
                "answer": "Test answer",
                "sources": [],
                "chunks_used": 0,
            }

            response = self.client.post(
                "/chatbot/chat/",
                {
                    "query": "Test query",
                    "conversation_id": invalid_id,
                    "save_conversation": True,
                },
            )

            # Should succeed (creates new conversation)
            self.assertEqual(response.status_code, status.HTTP_200_OK)

            # Should create new conversation despite invalid ID
            self.assertEqual(Conversation.objects.filter(user=self.user).count(), 1)

    def test_save_conversation_false(self):
        """Test when save_conversation=False (no persistence)"""
        with patch(
            "chatbot.services.rag_service.RAGService.generate_answer"
        ) as mock_generate:
            mock_generate.return_value = {
                "answer": "Test answer",
                "sources": [],
                "chunks_used": 0,
            }

            initial_count = Conversation.objects.count()

            response = self.client.post(
                "/chatbot/chat/", {"query": "Test query", "save_conversation": False}
            )

            self.assertEqual(response.status_code, status.HTTP_200_OK)

            # Should NOT create conversation
            self.assertEqual(Conversation.objects.count(), initial_count)

            # Should NOT have conversation_id in response
            self.assertNotIn("conversation_id", response.data)

    def test_empty_conversation_history(self):
        """Test conversation with no previous messages"""
        # Create empty conversation
        conversation = Conversation.objects.create(
            user=self.user, title="Empty conversation"
        )

        with patch(
            "chatbot.services.rag_service.RAGService.generate_answer"
        ) as mock_generate:
            mock_generate.return_value = {
                "answer": "Test answer",
                "sources": [],
                "chunks_used": 0,
            }

            response = self.client.post(
                "/chatbot/chat/",
                {
                    "query": "First message in empty conversation",
                    "conversation_id": conversation.id,
                    "save_conversation": True,
                },
            )

            self.assertEqual(response.status_code, status.HTTP_200_OK)

            # Verify conversation_history was empty list
            mock_generate.assert_called_once()
            call_kwargs = mock_generate.call_args.kwargs
            self.assertEqual(call_kwargs.get("conversation_history"), [])

    def test_query_validation_edge_cases(self):
        """Test various query edge cases"""
        test_cases = [
            # (query, expected_status, description)
            ("   ", status.HTTP_400_BAD_REQUEST, "Whitespace only"),
            ("\n\n\n", status.HTTP_400_BAD_REQUEST, "Newlines only"),
            ("a" * 1001, status.HTTP_400_BAD_REQUEST, "Too long"),
            ("Valid query?", status.HTTP_200_OK, "Valid with question mark"),
            ("Test.", status.HTTP_200_OK, "Valid with period"),
        ]

        for query, expected_status, description in test_cases:
            with self.subTest(description=description):
                with patch("chatbot.services.rag_service.RAGService.generate_answer"):
                    response = self.client.post(
                        "/chatbot/chat/", {"query": query, "save_conversation": False}
                    )

                    self.assertEqual(
                        response.status_code,
                        expected_status,
                        f"Failed for: {description}",
                    )
