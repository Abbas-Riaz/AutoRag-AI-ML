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
