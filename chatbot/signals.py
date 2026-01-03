from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import UploadedDocument, ScrapedURL
from .services.document_processor import DocumentProcessor
from .services.embedding_service import EmbeddingService
import logging

logger = logging.getLogger(__name__)


@receiver(post_save, sender=UploadedDocument)
def auto_process_and_embed_document(sender, instance, created, **kwargs):
    """Automatically process and embed newly uploaded documents"""
    if created and not instance.is_processed:
        logger.info(f"Auto-processing document: {instance.id}")

        # Step 1: Process document (extract + chunk)
        processor = DocumentProcessor()
        success = processor.process_document(instance)


        # Step 2: Generate embeddings if processing succeeded
        if success:
            logger.info(f"Auto-embedding document: {instance.id}")
            embedding_service = EmbeddingService()
            embedding_service.embed_document(instance.id)


@receiver(post_save, sender=ScrapedURL)
def auto_process_and_embed_url(sender, instance, created, **kwargs):
    """Automatically process and embed newly added URLs"""
    if created and instance.scrape_status == "pending":
        logger.info(f"Auto-processing URL: {instance.id}")

        # Step 1: Process URL (scrape + chunk)
        processor = DocumentProcessor()
        success = processor.process_url(instance)

        # Step 2: Generate embeddings if processing succeeded
        if success:
            logger.info(f"Auto-embedding URL: {instance.id}")
            embedding_service = EmbeddingService()
            embedding_service.embed_url(instance.id)
