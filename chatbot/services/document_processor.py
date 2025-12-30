import logging
from typing import Optional
from django.db import transaction
from langchain_text_splitters import RecursiveCharacterTextSplitter
from chatbot.models import UploadedDocument, ScrapedURL, DocumentChunk
from .pdf_extractor import PDFExtractor, PDFExtractionError
from .csv_extractor import CSVExtractor, CSVExtractionError
from .url_scraper import URLScraper, ScrapingError
from .text_cleaner import TextCleaner

logger = logging.getLogger(__name__)


class DocumentProcessor:
    """
    Hybrid processor: Custom extractors + LangChain chunking
    Industry best practice approach
    """

    def __init__(self, chunk_size=1000, chunk_overlap=200):
        """
        Initialize processor

        Args:
            chunk_size: Target characters per chunk
            chunk_overlap: Characters to overlap between chunks
        """
        # Custom extractors (high quality)
        self.pdf_extractor = PDFExtractor()
        self.csv_extractor = CSVExtractor()
        self.url_scraper = URLScraper()
        self.text_cleaner = TextCleaner()

        # LangChain text splitter (industry standard)
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""],  # Semantic boundaries
        )

    def process_document(self, document: UploadedDocument) -> bool:
        """
        Process uploaded document: custom extract → clean → LangChain chunk → store

        Args:
            document: UploadedDocument instance

        Returns:
            True if successful
        """
        try:
            logger.info(f"Processing document {document.id}: {document.file_name}")

            # Step 1: Extract with custom extractors (high quality)
            if document.file_type == "pdf":
                raw_text = self.pdf_extractor.extract(document.file.path)
            elif document.file_type == "csv":
                raw_text = self.csv_extractor.extract(document.file.path)
            else:
                raise ValueError(f"Unsupported file type: {document.file_type}")

            # Step 2: Clean text
            clean_text = self.text_cleaner.clean(raw_text)

            if not clean_text:
                raise ValueError("No text extracted after cleaning")

            # Step 3: Chunk with LangChain (industry standard)
            chunks = self.text_splitter.split_text(clean_text)
            print(chunks)

            # Step 4: Store chunks
            self._save_chunks(chunks, document=document, url=None, user=document.user)

            # Step 5: Mark as processed
            document.is_processed = True
            document.processing_error = None
            document.save()

            logger.info(
                f"Successfully processed document {document.id}, created {len(chunks)} chunks"
            )
            return True

        except (PDFExtractionError, CSVExtractionError, ValueError) as e:
            logger.error(f"Processing failed for document {document.id}: {str(e)}")
            document.processing_error = str(e)
            document.is_processed = False
            document.save()
            return False
        except Exception as e:
            logger.exception(f"Unexpected error processing document {document.id}")
            document.processing_error = f"Unexpected error: {str(e)}"
            document.is_processed = False
            document.save()
            return False

    def process_url(self, scraped_url: ScrapedURL) -> bool:
        """
        Process URL: custom scrape → clean → LangChain chunk → store

        Args:
            scraped_url: ScrapedURL instance

        Returns:
            True if successful
        """
        try:
            logger.info(f"Processing URL {scraped_url.id}: {scraped_url.url}")

            # Step 1: Scrape with BeautifulSoup (high quality)
            raw_text = self.url_scraper.scrape(scraped_url.url)

            # Step 2: Clean text
            clean_text = self.text_cleaner.clean(raw_text)

            if not clean_text:
                raise ValueError("No text extracted after cleaning")

            # Step 3: Chunk with LangChain
            chunks = self.text_splitter.split_text(clean_text)
            print(chunks)

            # Step 4: Store chunks
            self._save_chunks(
                chunks, document=None, url=scraped_url, user=scraped_url.user
            )

            # Step 5: Update status
            scraped_url.scrape_status = "success"
            scraped_url.processing_error = None
            scraped_url.save()

            logger.info(
                f"Successfully processed URL {scraped_url.id}, created {len(chunks)} chunks"
            )
            return True

        except ScrapingError as e:
            logger.error(f"Scraping failed for URL {scraped_url.id}: {str(e)}")
            scraped_url.scrape_status = "failed"
            scraped_url.processing_error = str(e)
            scraped_url.save()
            return False
        except Exception as e:
            logger.exception(f"Unexpected error processing URL {scraped_url.id}")
            scraped_url.scrape_status = "failed"
            scraped_url.processing_error = f"Unexpected error: {str(e)}"
            scraped_url.save()
            return False

    def _save_chunks(
        self,
        chunks: list,
        document: Optional[UploadedDocument],
        url: Optional[ScrapedURL],
        user,
    ):
        """
        Save text chunks to database

        Args:
            chunks: List of text strings
            document: Source document (if from file)
            url: Source URL (if from web)
            user: Owner user
        """
        chunk_objects = []

        for i, chunk_text in enumerate(chunks):
            # Rough token count (1 token ≈ 4 characters)
            token_count = len(chunk_text) // 4

            chunk_objects.append(
                DocumentChunk(
                    document=document,
                    url=url,
                    user=user,
                    chunk_text=chunk_text,
                    chunk_index=i,
                    token_count=token_count,
                )
            )

        # Bulk create for performance
        with transaction.atomic():
            DocumentChunk.objects.bulk_create(chunk_objects)
