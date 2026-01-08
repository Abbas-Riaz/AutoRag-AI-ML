from django.urls import path
from . import views

urlpatterns = [
    # Upload endpoint (handles both PDF and CSV)
    path(
        "upload/<str:file_type>/",
        views.UploadDocumentView.as_view(),
        name="upload-document",
    ),
    # URL submission
    path("add-url/", views.AddURLView.as_view(), name="add-url"),
    # List and detail endpoints
    path("uploads/", views.ListUploadsView.as_view(), name="list-uploads"),
    path(
        "uploads/<int:pk>/", views.DocumentDetailView.as_view(), name="document-detail"
    ),
    # Delete endpoints
    path(
        "delete/<str:upload_type>/<int:pk>/",
        views.DeleteUploadView.as_view(),
        name="delete-upload",
    ),
    # Processing endpoints
    path(
        "process/document/<int:document_id>/",
        views.ProcessDocumentView.as_view(),
        name="process-document",
    ),
    path(
        "documents/<int:document_id>/chunks/",
        views.DocumentChunksView.as_view(),
        name="document-chunks",
    ),
    path(
        "processing/status/",
        views.ProcessingStatusView.as_view(),
        name="processing-status",
    ),
    # Embedding endpoints
    path(
        "embeddings/document/<int:document_id>/",
        views.GenerateEmbeddingsView.as_view(),
        name="generate-embeddings",
    ),
    path(
        "embeddings/status/",
        views.EmbeddingStatusView.as_view(),
        name="embedding-status",
    ),
    # Search endpoint
    path("search/", views.VectorSearchView.as_view(), name="vector-search"),
    # RAG Chat endpoints
    path("chat/", views.RAGChatView.as_view(), name="rag-chat"),
    # RAG Chat endpoints
    path("chat/", views.RAGChatView.as_view(), name="rag-chat"),
    # Conversation management
    path(
        "conversations/",
        views.ConversationListView.as_view(),
        name="conversations-list",
    ),
    path(
        "conversations/<int:conversation_id>/",
        views.ConversationDetailView.as_view(),
        name="conversation-detail",
    ),
]
