from rest_framework import serializers
from .models import UploadedDocument, ScrapedURL, DocumentChunk, Message, Conversation
from .validators import (
    validate_pdf_file,
    validate_csv_file,
    validate_url,
    sanitize_filename,
)


class UploadedDocumentSerializer(serializers.ModelSerializer):
    """Serializer for uploaded documents (PDF, CSV)"""

    file = serializers.FileField(write_only=True)
    file_url = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = UploadedDocument
        fields = [
            "id",
            "file",
            "file_name",
            "file_type",
            "file_size",
            "uploaded_at",
            "is_processed",
            "file_url",
        ]
        read_only_fields = [
            "id",
            "file_name",
            "file_size",
            "uploaded_at",
            "is_processed",
            "file_url",
        ]

    def get_file_url(self, obj):
        """Return full URL for the file"""
        request = self.context.get("request")
        if obj.file and request:
            return request.build_absolute_uri(obj.file.url)
        return None

    def validate_file(self, file):
        """Validate file based on type"""
        file_type = self.initial_data.get("file_type")

        if file_type == "pdf":
            return validate_pdf_file(file)
        elif file_type == "csv":
            return validate_csv_file(file)
        else:
            raise serializers.ValidationError("Invalid file type. Must be pdf or csv.")

    def create(self, validated_data):
        """Create document with sanitized filename"""
        file = validated_data["file"]

        # Sanitize filename
        sanitized_name = sanitize_filename(file.name)
        file.name = sanitized_name

        # Create document
        document = UploadedDocument.objects.create(
            user=self.context["request"].user,
            file=file,
            file_name=file.name,
            file_type=validated_data["file_type"],
            file_size=file.size,
        )

        return document


class ScrapedURLSerializer(serializers.ModelSerializer):
    """Serializer for scraped URLs"""

    class Meta:
        model = ScrapedURL
        fields = [
            "id",
            "url",
            "title",
            "added_at",
            "last_scraped",
            "is_active",
            "scrape_status",
        ]
        read_only_fields = ["id", "title", "added_at", "last_scraped", "scrape_status"]

    def validate_url(self, value):
        """Validate URL format and accessibility"""
        return validate_url(value)

    def create(self, validated_data):
        """Create URL entry with user"""
        url_entry = ScrapedURL.objects.create(
            user=self.context["request"].user, url=validated_data["url"]
        )
        return url_entry


class DocumentChunkSerializer(serializers.ModelSerializer):
    """Serializer for document chunks"""

    class Meta:
        model = DocumentChunk
        fields = ["id", "chunk_index", "chunk_text", "token_count", "created_at"]
        read_only_fields = ["id", "created_at"]


class VectorSearchResultSerializer(serializers.Serializer):
    """Serializer for vector search results"""

    chunk_id = serializers.IntegerField()
    chunk_text = serializers.CharField()
    chunk_index = serializers.IntegerField()
    similarity_score = serializers.FloatField()
    source_type = serializers.CharField()
    source_name = serializers.CharField()

    def to_representation(self, instance):
        """Custom representation for search results"""
        chunk, score = instance  # Unpack tuple

        # Determine source
        if chunk.document:
            source_type = "document"
            source_name = chunk.document.file_name
        elif chunk.url:
            source_type = "url"
            source_name = chunk.url.url
        else:
            source_type = "unknown"
            source_name = "N/A"

        return {
            "chunk_id": chunk.id,
            "chunk_text": chunk.chunk_text,
            "chunk_index": chunk.chunk_index,
            "similarity_score": round(score, 4),
            "source_type": source_type,
            "source_name": source_name,
        }


class MessageSerializer(serializers.ModelSerializer):
    """Serializer for conversation messages"""

    class Meta:
        model = Message
        fields = ["id", "role", "content", "chunks_used", "created_at"]
        read_only_fields = ["id", "created_at"]


class ConversationSerializer(serializers.ModelSerializer):
    """Serializer for conversations"""

    messages = MessageSerializer(many=True, read_only=True)
    message_count = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = [
            "id",
            "title",
            "created_at",
            "updated_at",
            "messages",
            "message_count",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def get_message_count(self, obj):
        return obj.messages.count()


class RAGQuerySerializer(serializers.Serializer):
    """Serializer for RAG query requests"""

    query = serializers.CharField(required=True, max_length=1000)
    document_id = serializers.IntegerField(required=False, allow_null=True)
    url_id = serializers.IntegerField(required=False, allow_null=True)
    conversation_id = serializers.IntegerField(required=False, allow_null=True)
    save_conversation = serializers.BooleanField(default=True)


class RAGResponseSerializer(serializers.Serializer):
    """Serializer for RAG responses"""

    answer = serializers.CharField()
    sources = serializers.ListField()
    chunks_used = serializers.IntegerField()
    model = serializers.CharField(required=False)
    conversation_id = serializers.IntegerField(required=False)


from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework import status
from unittest.mock import patch
from chatbot.models import Conversation, Message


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
