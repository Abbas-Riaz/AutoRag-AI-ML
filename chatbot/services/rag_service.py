import logging
from typing import List, Dict, Optional
from django.conf import settings
import openai
from chatbot.models import DocumentChunk
from .vector_search import VectorSearchService

logger = logging.getLogger(__name__)


class RAGService:
    """
    Retrieval Augmented Generation (RAG) Service
    Combines vector search with LLM to generate context-aware answers
    """

    def __init__(self):
        """Initialize RAG service with OpenRouter LLM"""
        self.client = openai.OpenAI(
            api_key=settings.OPENROUTER_API_KEY,
            base_url=settings.LLM_CONFIG["API_BASE"],
        )
        self.vector_search = VectorSearchService()
        self.model = settings.LLM_CONFIG["MODEL"]
        self.temperature = settings.LLM_CONFIG["TEMPERATURE"]
        self.max_tokens = settings.LLM_CONFIG["MAX_TOKENS"]
        self.top_chunks = settings.LLM_CONFIG["TOP_CHUNKS"]

    def generate_answer(
        self,
        query: str,
        user_id: int,
        document_id: Optional[int] = None,
        url_id: Optional[int] = None,
        conversation_history: Optional[List[Dict]] = None,
    ) -> Dict:
        """
        Generate answer using RAG (Retrieval + LLM)

        Args:
            query: User's question
            user_id: User ID for filtering
            document_id: Optional document filter
            url_id: Optional URL filter
            conversation_history: Previous messages for context

        Returns:
            Dictionary with answer, sources, and metadata
        """
        try:
            logger.info(f"RAG query: {query}")

            # Step 1: Retrieve relevant chunks
            relevant_chunks = self.vector_search.similarity_search(
                query=query,
                user_id=user_id,
                top_k=self.top_chunks,
                document_id=document_id,
                url_id=url_id,
            )

            if not relevant_chunks:
                return {
                    "answer": "I couldn't find any relevant information in your documents to answer this question.",
                    "sources": [],
                    "chunks_used": 0,
                }

            logger.info(f"Retrieved {len(relevant_chunks)} relevant chunks")

            # Step 2: Build context from chunks
            context = self._build_context(relevant_chunks)

            # Step 3: Build prompt
            system_prompt = self._build_system_prompt()
            user_prompt = self._build_user_prompt(query, context)

            # Step 4: Generate answer with LLM
            messages = [{"role": "system", "content": system_prompt}]

            # Add conversation history if provided
            if conversation_history:
                messages.extend(conversation_history)

            messages.append({"role": "user", "content": user_prompt})

            logger.info("Generating LLM response...")
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
            )

            answer = response.choices[0].message.content

            # Step 5: Build response with sources
            sources = self._extract_sources(relevant_chunks)

            logger.info("RAG answer generated successfully")

            return {
                "answer": answer,
                "sources": sources,
                "chunks_used": len(relevant_chunks),
                "model": self.model,
            }

        except Exception as e:
            logger.error(f"RAG generation failed: {e}")
            return {
                "answer": "I apologize, but I encountered an error while generating the answer. Please try again.",
                "sources": [],
                "chunks_used": 0,
                "error": str(e),
            }

    def _build_context(self, chunks_with_scores: List[tuple]) -> str:
        """
        Build context string from retrieved chunks

        Args:
            chunks_with_scores: List of (DocumentChunk, similarity_score) tuples

        Returns:
            Formatted context string
        """
        context_parts = []

        for i, (chunk, score) in enumerate(chunks_with_scores, 1):
            # Determine source
            if chunk.document:
                source = f"Document: {chunk.document.file_name}"
            elif chunk.url:
                source = f"URL: {chunk.url.url}"
            else:
                source = "Unknown source"

            context_parts.append(
                f"[Context {i}] (Relevance: {score:.2f})\n"
                f"Source: {source}\n"
                f"Content: {chunk.chunk_text}\n"
            )

        return "\n".join(context_parts)

    def _build_system_prompt(self) -> str:
        """Build system prompt for LLM"""
        return """You are a helpful AI assistant that answers questions based on provided context from documents.

Your role:
- Answer questions using ONLY the information provided in the context
- Be accurate and precise
- If the context doesn't contain the answer, say so clearly
- Cite sources when possible by mentioning the document or URL name
- Be concise but thorough
- If the question is unclear, ask for clarification

Important:
- DO NOT make up information not present in the context
- DO NOT use external knowledge
- Always base your answers on the provided context"""

    def _build_user_prompt(self, query: str, context: str) -> str:
        """
        Build user prompt with query and context

        Args:
            query: User's question
            context: Retrieved context from documents

        Returns:
            Formatted prompt
        """
        return f"""Based on the following context, please answer the question.

Context:
{context}

Question: {query}

Answer:"""

    def _extract_sources(self, chunks_with_scores: List[tuple]) -> List[Dict]:
        """
        Extract source information from chunks

        Args:
            chunks_with_scores: List of (DocumentChunk, similarity_score) tuples

        Returns:
            List of source dictionaries
        """
        sources = []

        for chunk, score in chunks_with_scores:
            if chunk.document:
                source_info = {
                    "type": "document",
                    "name": chunk.document.file_name,
                    "id": chunk.document.id,
                    "chunk_id": chunk.id,
                    "chunk_index": chunk.chunk_index,
                    "relevance_score": round(score, 4),
                    "preview": (
                        chunk.chunk_text[:150] + "..."
                        if len(chunk.chunk_text) > 150
                        else chunk.chunk_text
                    ),
                }
            elif chunk.url:
                source_info = {
                    "type": "url",
                    "name": chunk.url.url,
                    "id": chunk.url.id,
                    "chunk_id": chunk.id,
                    "chunk_index": chunk.chunk_index,
                    "relevance_score": round(score, 4),
                    "preview": (
                        chunk.chunk_text[:150] + "..."
                        if len(chunk.chunk_text) > 150
                        else chunk.chunk_text
                    ),
                }
            else:
                continue

            sources.append(source_info)

        return sources

    def generate_streaming_answer(
        self, query: str, user_id: int, document_id: Optional[int] = None
    ):
        """
        Generate answer with streaming (for real-time UI updates)

        Args:
            query: User's question
            user_id: User ID
            document_id: Optional document filter

        Yields:
            Chunks of generated text
        """
        try:
            # Retrieve chunks
            relevant_chunks = self.vector_search.similarity_search(
                query=query,
                user_id=user_id,
                top_k=self.top_chunks,
                document_id=document_id,
            )

            if not relevant_chunks:
                yield "I couldn't find relevant information in your documents."
                return

            # Build context and prompt
            context = self._build_context(relevant_chunks)
            system_prompt = self._build_system_prompt()
            user_prompt = self._build_user_prompt(query, context)

            # Stream response
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ]

            stream = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                stream=True,
            )

            for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content

        except Exception as e:
            logger.error(f"Streaming generation failed: {e}")
            yield f"Error: {str(e)}"
