import logging
from typing import List, Tuple
from chatbot.models import DocumentChunk
from .embedding_service import EmbeddingService

logger = logging.getLogger(__name__)


class VectorSearchService:
    """
    Perform similarity search on embedded chunks using cosine similarity
    """

    def __init__(self):
        """Initialize vector search service"""
        self.embedding_service = EmbeddingService()

    def cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """
        Calculate cosine similarity between two vectors

        Args:
            vec1: First vector
            vec2: Second vector

        Returns:
            Similarity score (0 to 1)
        """
        import math

        # Dot product
        dot_product = sum(a * b for a, b in zip(vec1, vec2))

        # Magnitudes
        magnitude1 = math.sqrt(sum(a * a for a in vec1))
        magnitude2 = math.sqrt(sum(b * b for b in vec2))

        # Avoid division by zero
        if magnitude1 == 0 or magnitude2 == 0:
            return 0.0

        return dot_product / (magnitude1 * magnitude2)

    def similarity_search(
        self,
        query: str,
        user_id: int,
        top_k: int = 5,
        document_id: int = None,
        url_id: int = None,
    ) -> List[Tuple[DocumentChunk, float]]:
        """
        Search for similar chunks using cosine similarity

        Args:
            query: Search query text
            user_id: User ID (for filtering)
            top_k: Number of results to return
            document_id: Optional - filter by specific document
            url_id: Optional - filter by specific URL

        Returns:
            List of (DocumentChunk, similarity_score) tuples
        """
        try:
            # Generate embedding for query
            query_embedding = self.embedding_service.generate_embedding_for_query(query)

            if not query_embedding:
                logger.error("Failed to generate query embedding")
                return []

            # Build base query - only user's chunks with embeddings
            queryset = DocumentChunk.objects.filter(
                user_id=user_id, embedding__isnull=False
            )

            # Apply filters
            if document_id:
                queryset = queryset.filter(document_id=document_id)
            if url_id:
                queryset = queryset.filter(url_id=url_id)

            # Calculate similarity for all chunks
            chunk_scores = []
            for chunk in queryset:
                similarity = self.cosine_similarity(query_embedding, chunk.embedding)
                chunk_scores.append((chunk, similarity))

            # Sort by similarity (highest first) and get top_k
            chunk_scores.sort(key=lambda x: x[1], reverse=True)
            results = chunk_scores[:top_k]

            logger.info(f"Found {len(results)} similar chunks for query")
            return results

        except Exception as e:
            logger.error(f"Vector search failed: {e}")
            return []

    def find_similar_chunks(
        self, chunk_id: int, top_k: int = 5
    ) -> List[Tuple[DocumentChunk, float]]:
        """
        Find chunks similar to a given chunk

        Args:
            chunk_id: ID of reference chunk
            top_k: Number of results to return

        Returns:
            List of (DocumentChunk, similarity_score) tuples
        """
        try:
            # Get reference chunk
            reference_chunk = DocumentChunk.objects.get(id=chunk_id)

            if not reference_chunk.embedding:
                logger.error(f"Chunk {chunk_id} has no embedding")
                return []

            # Get all other chunks from same user
            other_chunks = DocumentChunk.objects.filter(
                user_id=reference_chunk.user_id, embedding__isnull=False
            ).exclude(id=chunk_id)

            # Calculate similarities
            chunk_scores = []
            for chunk in other_chunks:
                similarity = self.cosine_similarity(
                    reference_chunk.embedding, chunk.embedding
                )
                chunk_scores.append((chunk, similarity))

            # Sort and get top_k
            chunk_scores.sort(key=lambda x: x[1], reverse=True)
            results = chunk_scores[:top_k]

            return results

        except DocumentChunk.DoesNotExist:
            logger.error(f"Chunk {chunk_id} not found")
            return []
        except Exception as e:
            logger.error(f"Similar chunks search failed: {e}")
            return []
