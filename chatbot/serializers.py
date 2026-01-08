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
    """Serializer for Message model in conversations

    Serializes message data for API responses, including role (user/assistant),
    content, and metadata about chunks used for RAG responses.
    """

    class Meta:
        model = Message
        fields = ["id", "role", "content", "chunks_used", "created_at"]
        read_only_fields = ["id", "created_at"]

    def to_representation(self, instance):
        """
        Custom representation for Message objects

        Args:
            instance: Message model instance

        Returns:
            dict: Serialized message data
        """
        representation = super().to_representation(instance)
        # Add any custom formatting here if needed
        return representation


class ConversationSerializer(serializers.ModelSerializer):
    """Serializer for Conversation model with nested messages

    Provides conversation data including all associated messages,
    message count, and conversation metadata for API responses.
    """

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
        """
        Returns the count of messages in a conversation

        Args:
            obj: Conversation model instance

        Returns:
            int: Number of messages in the conversation

        Note:
            Uses database count() method for efficiency rather than len()
        """
        return obj.messages.count()


class RAGQuerySerializer(serializers.Serializer):
    """Serializer for validating RAG query requests

    Validates and sanitizes input for RAG chat queries, including
    query text, optional filters, and conversation settings.
    """

    query = serializers.CharField(
        required=True,
        max_length=1000,
        help_text="The question to ask about your documents (max 1000 characters)",
    )
    document_id = serializers.IntegerField(
        required=False,
        allow_null=True,
        help_text="Optional: Filter search to a specific document by ID",
    )
    url_id = serializers.IntegerField(
        required=False,
        allow_null=True,
        help_text="Optional: Filter search to a specific URL by ID",
    )
    conversation_id = serializers.IntegerField(
        required=False,
        allow_null=True,
        help_text="Optional: Continue existing conversation by ID",
    )
    save_conversation = serializers.BooleanField(
        default=True, help_text="Whether to save this exchange to conversation history"
    )

    def validate_query(self, value):
        """
        Validate and sanitize the query string

        Args:
            value: Query string from user

        Returns:
            str: Trimmed and validated query

        Raises:
            serializers.ValidationError: If query is empty after stripping
        """
        stripped_value = value.strip()
        if not stripped_value:
            raise serializers.ValidationError("Query cannot be empty")
        return stripped_value

    def validate_conversation_id(self, value):
        """
        Validate conversation_id exists and belongs to current user

        Args:
            value: Conversation ID to validate

        Returns:
            int: Validated conversation ID or None

        Note:
            Returns None if validation fails to allow creating new conversation
        """
        if value:
            request = self.context.get("request")
            if (
                request
                and not Conversation.objects.filter(
                    id=value, user=request.user
                ).exists()
            ):
                # Return None to allow graceful fallback to new conversation
                return None
        return value


class RAGResponseSerializer(serializers.Serializer):
    """Serializer for formatting RAG API responses

    Standardizes the response format for RAG queries, including
    the generated answer, source citations, and metadata.
    """

    answer = serializers.CharField(
        help_text="The LLM-generated answer based on retrieved context"
    )
    sources = serializers.ListField(
        help_text="List of document/URL sources used for the answer"
    )
    chunks_used = serializers.IntegerField(
        help_text="Number of document chunks used as context"
    )
    model = serializers.CharField(
        required=False,
        help_text="LLM model used for generation (e.g., 'openai/gpt-3.5-turbo')",
    )
    conversation_id = serializers.IntegerField(
        required=False, help_text="ID of the conversation this exchange was saved to"
    )

    def to_representation(self, instance):
        """
        Format the RAG response with consistent structure

        Args:
            instance: Dictionary containing RAG response data

        Returns:
            dict: Formatted response with all required fields
        """
        representation = super().to_representation(instance)

        # Ensure all required fields are present
        if "sources" not in representation:
            representation["sources"] = []
        if "chunks_used" not in representation:
            representation["chunks_used"] = 0

        return representation
