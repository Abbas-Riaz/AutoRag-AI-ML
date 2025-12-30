from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import UploadedDocument, ScrapedURL
from .services.document_processor import DocumentProcessor
import logging

logger = logging.getLogger(__name__)


@receiver(post_save, sender=UploadedDocument)
def auto_process_document(sender, instance, created, **kwargs):
    """Automatically process newly uploaded documents"""
    if created and not instance.is_processed:
        logger.info(f"Auto-processing new document: {instance.id}")
        processor = DocumentProcessor()
        processor.process_document(instance)


@receiver(post_save, sender=ScrapedURL)
def auto_process_url(sender, instance, created, **kwargs):
    """Automatically process newly added URLs"""
    if created and instance.scrape_status == "pending":
        logger.info(f"Auto-processing new URL: {instance.id}")
        processor = DocumentProcessor()
        processor.process_url(instance)
