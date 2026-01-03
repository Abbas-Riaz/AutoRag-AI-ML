import logging
from typing import List, Optional
from django.conf import settings
from django.utils import timezone
import openai
from chatbot.models import DocumentChunk

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


class EmbeddingService:
    """
    Generate and store embeddings using OpenRouter
    Uses text-embedding-ada-002 model
    """

    def __init__(self):
        """Initialize OpenAI client with OpenRouter configuration"""
        # Configure OpenAI client to use OpenRouter
        self.client = openai.OpenAI(
            api_key=settings.OPENROUTER_API_KEY,
            base_url=settings.EMBEDDING_CONFIG["API_BASE"],
        )
        self.batch_size = settings.EMBEDDING_CONFIG["BATCH_SIZE"]
        self.model_name = settings.EMBEDDING_CONFIG["MODEL"]

    def generate_embeddings_for_chunks(self, chunks: List[DocumentChunk]) -> int:
        """
        Generate embeddings for multiple chunks in batches

        Args:
            chunks: List of DocumentChunk objects without embeddings

        Returns:
            Number of chunks successfully embedded
        """
        if not chunks:
            logger.warning("No chunks provided for embedding generation")
            return 0

        success_count = 0

        # Process in batches to avoid rate limits
        for i in range(0, len(chunks), self.batch_size):
            batch = chunks[i : i + self.batch_size]

            try:
                # Extract texts from chunks
                texts = [chunk.chunk_text for chunk in batch]

                # Generate embeddings using OpenRouter
                logger.info(
                    f"Generating embeddings for batch {i//self.batch_size + 1} ({len(batch)} chunks)"
                )

                response = self.client.embeddings.create(
                    input=texts, model=self.model_name
                )

                # Extract vectors from response
                vectors = [item.embedding for item in response.data]

                # Store embeddings in database
                for chunk, vector in zip(batch, vectors):
                    chunk.embedding = vector
                    chunk.embedding_model = self.model_name
                    chunk.embedding_created_at = timezone.now()
                    chunk.save(
                        update_fields=[
                            "embedding",
                            "embedding_model",
                            "embedding_created_at",
                        ]
                    )
                    success_count += 1

                logger.info(f"Successfully embedded batch {i//self.batch_size + 1}")

            except Exception as e:
                logger.error(f"Failed to embed batch {i//self.batch_size + 1}: {e}")
                continue

        logger.info(
            f"Embedding generation complete: {success_count}/{len(chunks)} chunks embedded"
        )

        return success_count

    def generate_embedding_for_query(self, query: str) -> Optional[List[float]]:
        """
        Generate embedding for a single query string

        Args:
            query: User's search query

        Returns:
            Embedding vector or None if failed
        """
        try:
            response = self.client.embeddings.create(
                input=[query], model=self.model_name
            )

            vector = response.data[0].embedding
            return vector

        except Exception as e:
            logger.error(f"Failed to generate query embedding: {e}")
            return None

    def embed_document(self, document_id: int) -> bool:
        """
        Generate embeddings for all chunks of a specific document

        Args:
            document_id: ID of UploadedDocument

        Returns:
            True if successful
        """
        try:
            chunks = DocumentChunk.objects.filter(
                document_id=document_id, embedding__isnull=True
            )

            if not chunks.exists():
                logger.info(f"No chunks need embedding for document {document_id}")
                return True

            count = self.generate_embeddings_for_chunks(list(chunks))
            return count > 0

        except Exception as e:
            logger.error(f"Failed to embed document {document_id}: {e}")
            return False

    def embed_url(self, url_id: int) -> bool:
        """
        Generate embeddings for all chunks of a specific URL

        Args:
            url_id: ID of ScrapedURL

        Returns:
            True if successful
        """
        try:
            chunks = DocumentChunk.objects.filter(url_id=url_id, embedding__isnull=True)

            if not chunks.exists():
                logger.info(f"No chunks need embedding for URL {url_id}")
                return True

            count = self.generate_embeddings_for_chunks(list(chunks))
            return count > 0

        except Exception as e:
            logger.error(f"Failed to embed URL {url_id}: {e}")
            return False

    def embed_all_pending_chunks(self) -> int:
        """
        Generate embeddings for all chunks that don't have embeddings yet

        Returns:
            Number of chunks successfully embedded
        """
        try:
            pending_chunks = DocumentChunk.objects.filter(embedding__isnull=True)

            count = pending_chunks.count()
            if count == 0:
                logger.info("No pending chunks to embed")
                return 0

            logger.info(f"Found {count} chunks without embeddings")
            success_count = self.generate_embeddings_for_chunks(list(pending_chunks))

            return success_count

        except Exception as e:
            logger.error(f"Failed to embed pending chunks: {e}")
            return 0
