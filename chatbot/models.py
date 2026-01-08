from django.db import models
from django.contrib.auth.models import User
from django.contrib.postgres.fields import ArrayField


class UploadedDocument(models.Model):  # create table uploaddocument name primarty key
    """Stores uploaded PDF and CSV files with metadata"""

    FILE_TYPE_CHOICES = [
        ("pdf", "PDF"),
        ("csv", "CSV"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="documents")
    file = models.FileField(upload_to="uploads/%Y/%m/%d/")
    file_name = models.CharField(max_length=255)
    file_type = models.CharField(max_length=10, choices=FILE_TYPE_CHOICES)
    file_size = models.IntegerField()  # Size in bytes
    uploaded_at = models.DateTimeField(auto_now_add=True)
    is_processed = models.BooleanField(default=False)
    processing_error = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ["-uploaded_at"]
        indexes = [
            models.Index(fields=["user", "-uploaded_at"]),
            models.Index(fields=["is_processed"]),
        ]

    def __str__(self):
        return f"{self.file_name} - {self.user.username}"

    def delete(self, *args, **kwargs):
        """Delete file from storage when model is deleted"""
        self.file.delete()
        super().delete(*args, **kwargs)


class ScrapedURL(models.Model):
    """Stores URLs provided by users for content scraping"""

    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("success", "Success"),
        ("failed", "Failed"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="urls")
    url = models.URLField(max_length=500)
    title = models.CharField(max_length=255, blank=True)
    added_at = models.DateTimeField(auto_now_add=True)
    last_scraped = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    scrape_status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default="pending"
    )
    # Add to ScrapedURL model
    processing_error = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ["-added_at"]
        indexes = [
            models.Index(fields=["user", "-added_at"]),
        ]

    def __str__(self):
        return f"{self.url} - {self.user.username}"


class DocumentChunk(models.Model):
    """Stores individual text chunks from processed documents"""

    # Source tracking
    document = models.ForeignKey(
        UploadedDocument,
        on_delete=models.CASCADE,
        related_name="chunks",
        null=True,
        blank=True,
    )
    url = models.ForeignKey(
        ScrapedURL,
        on_delete=models.CASCADE,
        related_name="chunks",
        null=True,
        blank=True,
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="chunks")

    # Chunk content
    chunk_text = models.TextField()
    chunk_index = models.IntegerField()
    token_count = models.IntegerField()

    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)

    # For future embedding (Task 05)
    embedding_id = models.CharField(max_length=100, null=True, blank=True)

    # Vector embedding (pgvector)
    embedding = ArrayField(
        models.FloatField(),
        size=1536,  # text-embedding-3-small dimensions
        null=True,
        blank=True,
    )

    # Embedding metadata
    embedding_model = models.CharField(max_length=100, blank=True, null=True)
    embedding_created_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["document", "url", "chunk_index"]
        indexes = [
            models.Index(fields=["document", "chunk_index"]),
            models.Index(fields=["url", "chunk_index"]),
            models.Index(fields=["user"]),
        ]

    def __str__(self):
        source = self.document or self.url
        return f"Chunk {self.chunk_index} of {source}"


class Conversation(models.Model):
     """
    Represents a chat conversation between a user and the AI assistant.
    
    Each conversation stores metadata and serves as a container for related
    messages. Conversations are user-isolated and include timestamps for
    ordering and filtering.
    
    Attributes:
        user: ForeignKey to User who owns this conversation
        title: Short title summarizing the conversation (auto-generated from first query)
        created_at: DateTime when conversation was started
        updated_at: DateTime when last message was added
    """
  

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="conversations"
    )
    title = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return f"Conversation {self.id} - {self.user.username}"


class Message(models.Model):
    """
    Represents a single message in a conversation, either from user or assistant.

    Messages store the content, role (user/assistant), and metadata about
    RAG context usage. Used to maintain conversation history for context-aware
    responses.

    Attributes:
        conversation: ForeignKey to parent Conversation
        role: Either 'user' (human) or 'assistant' (AI)
        content: Text content of the message
        chunks_used: Number of document chunks used for RAG context (for assistant messages)
        created_at: DateTime when message was created
    """

    ROLE_CHOICES = [
        ("user", "User"),
        ("assistant", "Assistant"),
    ]

    conversation = models.ForeignKey(
        Conversation, on_delete=models.CASCADE, related_name="messages"
    )
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    content = models.TextField()
    chunks_used = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.role}: {self.content[:50]}..."
