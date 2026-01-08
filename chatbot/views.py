from rest_framework import status
from rest_framework.views import APIView
from rest_framework.generics import ListAPIView, DestroyAPIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from django.shortcuts import get_object_or_404
from .models import UploadedDocument, ScrapedURL
from .serializers import UploadedDocumentSerializer, ScrapedURLSerializer
from .models import DocumentChunk
from .serializers import DocumentChunkSerializer
from .services.document_processor import DocumentProcessor

"""embedding and storage of embedding related imports """
from .services.embedding_service import EmbeddingService
from .services.vector_search import VectorSearchService
from .serializers import VectorSearchResultSerializer
from django.conf import settings


"""views for chatbot"""
from .services.rag_service import RAGService
from .models import Conversation, Message
from .serializers import (
    RAGQuerySerializer,
    RAGResponseSerializer,
    ConversationSerializer,
    MessageSerializer,
)
from django.http import StreamingHttpResponse
import json


class UploadDocumentView(APIView):
    """
    Handles secure document uploads (PDF / CSV).

    - Validates file type, size, and MIME content
    - Prevents malicious uploads
    - Stores sanitized filenames
    """

    permission_classes = [IsAuthenticated]

    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, file_type):
        """Upload file based on URL parameter"""

        data = request.data.copy()

        data["file_type"] = file_type

        serializer = UploadedDocumentSerializer(data=data, context={"request": request})

        if serializer.is_valid():

            serializer.save()

            return Response(
                {
                    "status": "success",
                    "message": f"{file_type.upper()} uploaded successfully",
                    "data": serializer.data,
                },
                status=status.HTTP_201_CREATED,
            )

        return Response(
            {
                "status": "error",
                "message": "Upload failed",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


class AddURLView(APIView):
    """
    Accepts and validates external URLs.

    - Ensures valid URL format
    - Blocks localhost / private IPs (SSRF protection)
    - Verifies URL accessibility before saving
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        """Add URL for scraping"""
        serializer = ScrapedURLSerializer(
            data=request.data, context={"request": request}
        )

        if serializer.is_valid():
            serializer.save()
            return Response(
                {
                    "status": "success",
                    "message": "URL added successfully",
                    "data": serializer.data,
                },
                status=status.HTTP_201_CREATED,
            )

        return Response(
            {"status": "error", "message": "Invalid URL", "errors": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )


class ListUploadsView(APIView):
    """List all uploads (documents and URLs) for authenticated user"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Get all user's uploads"""
        # Get documents
        documents = UploadedDocument.objects.filter(user=request.user)
        doc_serializer = UploadedDocumentSerializer(
            documents, many=True, context={"request": request}
        )

        # Get URLs
        urls = ScrapedURL.objects.filter(user=request.user)
        url_serializer = ScrapedURLSerializer(urls, many=True)

        return Response(
            {
                "status": "success",
                "data": {
                    "documents": doc_serializer.data,
                    "urls": url_serializer.data,
                    "total_documents": documents.count(),
                    "total_urls": urls.count(),
                },
            },
            status=status.HTTP_200_OK,
        )


class DocumentDetailView(APIView):
    """Get details of a specific document"""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        """Get document details"""
        document = get_object_or_404(UploadedDocument, pk=pk, user=request.user)
        serializer = UploadedDocumentSerializer(document, context={"request": request})

        return Response(
            {"status": "success", "data": serializer.data}, status=status.HTTP_200_OK
        )


class DeleteUploadView(APIView):
    """Delete a document or URL"""

    permission_classes = [IsAuthenticated]

    def delete(self, request, upload_type, pk):
        """
        Delete upload by type and ID
        upload_type: 'document' or 'url'
        """
        if upload_type == "document":
            upload = get_object_or_404(UploadedDocument, pk=pk, user=request.user)
            upload_name = upload.file_name
        elif upload_type == "url":
            upload = get_object_or_404(ScrapedURL, pk=pk, user=request.user)
            upload_name = upload.url
        else:
            return Response(
                {
                    "status": "error",
                    "message": 'Invalid upload type. Must be "document" or "url"',
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        upload.delete()

        return Response(
            {
                "status": "success",
                "message": f"{upload_type.capitalize()} deleted successfully",
                "deleted_item": upload_name,
            },
            status=status.HTTP_200_OK,
        )


"""task four views """


class ProcessDocumentView(APIView):
    """Manually trigger document processing"""

    permission_classes = [IsAuthenticated]

    def post(self, request, document_id):
        """Process specific document"""
        document = get_object_or_404(
            UploadedDocument, id=document_id, user=request.user
        )

        if document.is_processed:
            return Response(
                {
                    "status": "info",
                    "message": "Document already processed",
                    "chunks_count": document.chunks.count(),
                },
                status=status.HTTP_200_OK,
            )

        processor = DocumentProcessor()
        success = processor.process_document(document)

        if success:
            return Response(
                {
                    "status": "success",
                    "message": "Document processed successfully",
                    "chunks_created": document.chunks.count(),
                },
                status=status.HTTP_200_OK,
            )
        else:
            return Response(
                {
                    "status": "error",
                    "message": "Processing failed",
                    "error": document.processing_error,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )


class DocumentChunksView(APIView):
    """View chunks for a document"""

    permission_classes = [IsAuthenticated]

    def get(self, request, document_id):
        """Get all chunks for document"""
        document = get_object_or_404(
            UploadedDocument, id=document_id, user=request.user
        )
        chunks = document.chunks.all()
        serializer = DocumentChunkSerializer(chunks, many=True)

        return Response(
            {
                "status": "success",
                "document_id": document.id,
                "document_name": document.file_name,
                "total_chunks": chunks.count(),
                "chunks": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class ProcessingStatusView(APIView):
    """Get processing statistics"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Get processing status"""
        user = request.user

        total_docs = UploadedDocument.objects.filter(user=user).count()
        processed_docs = UploadedDocument.objects.filter(
            user=user, is_processed=True
        ).count()

        total_urls = ScrapedURL.objects.filter(user=user).count()
        success_urls = ScrapedURL.objects.filter(
            user=user, scrape_status="success"
        ).count()

        total_chunks = DocumentChunk.objects.filter(user=user).count()

        return Response(
            {
                "status": "success",
                "data": {
                    "documents": {
                        "total": total_docs,
                        "processed": processed_docs,
                        "pending": total_docs - processed_docs,
                    },
                    "urls": {
                        "total": total_urls,
                        "success": success_urls,
                        "failed": ScrapedURL.objects.filter(
                            user=user, scrape_status="failed"
                        ).count(),
                    },
                    "total_chunks": total_chunks,
                },
            },
            status=status.HTTP_200_OK,
        )


"""embedding and storing embedding views list below"""


class GenerateEmbeddingsView(APIView):
    """Manually trigger embedding generation"""

    permission_classes = [IsAuthenticated]

    def post(self, request, document_id):
        """
        Generate embeddings for specific document

        POST /api/embeddings/document/<id>/
        """
        document = get_object_or_404(
            UploadedDocument, id=document_id, user=request.user
        )

        if not document.chunks.exists():
            return Response(
                {
                    "status": "error",
                    "message": "Document has no chunks. Process document first.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        embedding_service = EmbeddingService()
        success = embedding_service.embed_document(document_id)

        if success:
            embedded_count = document.chunks.filter(embedding__isnull=False).count()
            return Response(
                {
                    "status": "success",
                    "message": "Embeddings generated successfully",
                    "embedded_chunks": embedded_count,
                    "total_chunks": document.chunks.count(),
                },
                status=status.HTTP_200_OK,
            )
        else:
            return Response(
                {"status": "error", "message": "Embedding generation failed"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class VectorSearchView(APIView):
    """Perform semantic search on user's documents"""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        """
        Search for similar chunks

        POST /api/search/
        Body: {
            "query": "What is the return policy?",
            "top_k": 5,
            "document_id": 123
        }
        """
        query = request.data.get("query")
        top_k = request.data.get("top_k", 5)
        document_id = request.data.get("document_id")

        if not query:
            return Response(
                {"status": "error", "message": "Query is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        search_service = VectorSearchService()
        results = search_service.similarity_search(
            query=query, user_id=request.user.id, top_k=top_k, document_id=document_id
        )

        serializer = VectorSearchResultSerializer(results, many=True)

        return Response(
            {
                "status": "success",
                "query": query,
                "results_count": len(results),
                "results": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class EmbeddingStatusView(APIView):
    """Get embedding statistics"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        """
        Get embedding status for user's chunks

        GET /api/embeddings/status/
        """
        user = request.user

        total_chunks = DocumentChunk.objects.filter(user=user).count()
        embedded_chunks = DocumentChunk.objects.filter(
            user=user, embedding__isnull=False
        ).count()
        pending_chunks = total_chunks - embedded_chunks

        return Response(
            {
                "status": "success",
                "data": {
                    "total_chunks": total_chunks,
                    "embedded_chunks": embedded_chunks,
                    "pending_chunks": pending_chunks,
                    "embedding_model": settings.EMBEDDING_CONFIG["MODEL"],
                    "dimensions": settings.EMBEDDING_CONFIG["DIMENSIONS"],
                },
            },
            status=status.HTTP_200_OK,
        )


"views for chatbot queries and responses"
# class RAGChatView(APIView) :

#     def post ( self , request ):

#         serializer = RAGQuerySerializer(request.data)

#         if not serializer.is_valid():
#             return {
#                 "error ": "wrong message "
#             }
#         data = serializer.validated_data

#         query = data["query"]

#         conversation= None
#         conversation_history = None


class RAGChatView(APIView):
    """
    RAG-powered chatbot endpoint
    Combines retrieval + LLM to answer questions
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        """
        Generate answer using RAG

        POST /api/chat/
        Body: {
            "query": "What is the return policy?",
            "document_id": 123,  // optional
            "conversation_id": 45,  // optional
            "save_conversation": true
        }
        """
        # Validate input
        serializer = RAGQuerySerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {
                    "status": "error",
                    "message": "Invalid input",
                    "errors": serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        data = serializer.validated_data
        query = data["query"]
        document_id = data.get("document_id")
        url_id = data.get("url_id")
        conversation_id = data.get("conversation_id")
        save_conversation = data.get("save_conversation", True)

        # Get or create conversation
        conversation = None
        conversation_history = None

        if conversation_id:
            try:
                conversation = Conversation.objects.get(
                    id=conversation_id, user=request.user
                )
                # Build conversation history for context
                conversation_history = [
                    {"role": msg.role, "content": msg.content}
                    for msg in conversation.messages.all()[-10:]  # Last 10 messages
                ]
            except Conversation.DoesNotExist:
                pass

        # Generate answer using RAG
        rag_service = RAGService()
        result = rag_service.generate_answer(
            query=query,
            user_id=request.user.id,
            document_id=document_id,
            url_id=url_id,
            conversation_history=conversation_history,
        )

        # Save conversation if requested
        if save_conversation:
            if not conversation:
                # Create new conversation
                conversation = Conversation.objects.create(
                    user=request.user,
                    title=query[:100],  # Use first 100 chars of query as title
                )

            # Save user message
            Message.objects.create(
                conversation=conversation, role="user", content=query
            )

            # Save assistant message
            Message.objects.create(
                conversation=conversation,
                role="assistant",
                content=result["answer"],
                chunks_used=result["chunks_used"],
            )

            result["conversation_id"] = conversation.id

        # Return response
        response_serializer = RAGResponseSerializer(result)

        return Response(
            {"status": "success", **response_serializer.data}, status=status.HTTP_200_OK
        )


class ConversationListView(APIView):
    """List all user's conversations"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        """
        Get all conversations for user

        GET /api/conversations/
        """
        conversations = Conversation.objects.filter(user=request.user)
        serializer = ConversationSerializer(conversations, many=True)

        return Response(
            {
                "status": "success",
                "count": conversations.count(),
                "conversations": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class ConversationDetailView(APIView):
    """Get or delete specific conversation"""

    permission_classes = [IsAuthenticated]

    def get(self, request, conversation_id):
        """
        Get conversation with all messages

        GET /api/conversations/<id>/
        """
        conversation = get_object_or_404(
            Conversation, id=conversation_id, user=request.user
        )

        serializer = ConversationSerializer(conversation)

        return Response(
            {"status": "success", "conversation": serializer.data},
            status=status.HTTP_200_OK,
        )

    def delete(self, request, conversation_id):
        """
        Delete conversation

        DELETE /api/conversations/<id>/
        """
        conversation = get_object_or_404(
            Conversation, id=conversation_id, user=request.user
        )

        conversation.delete()

        return Response(
            {"status": "success", "message": "Conversation deleted"},
            status=status.HTTP_200_OK,
        )


class StreamingChatView(APIView):
    """
    Streaming RAG chat endpoint for real-time responses
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        """
        Generate streaming answer

        POST /api/chat/stream/
        Body: {
            "query": "What is the return policy?",
            "document_id": 123
        }
        """
        query = request.data.get("query")
        document_id = request.data.get("document_id")

        if not query:
            return Response(
                {"status": "error", "message": "Query is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        def event_stream():
            rag_service = RAGService()

            for chunk in rag_service.generate_streaming_answer(
                query=query, user_id=request.user.id, document_id=document_id
            ):
                yield f"data: {json.dumps({'chunk': chunk})}\n\n"
