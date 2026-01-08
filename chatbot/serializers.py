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
