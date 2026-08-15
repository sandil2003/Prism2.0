import math
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.database.models.models import PaperChunk
from app.providers.embeddings.embedding_provider import EmbeddingProvider

class VectorRetriever:
    """Retrieves relevant text chunks for agents using vector cosine similarity search."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.provider = EmbeddingProvider()

    async def retrieve_relevant_chunks(
        self,
        paper_id: str,
        query: str,
        top_k: int = 4,
        section_filter: Optional[str] = None
    ) -> List[PaperChunk]:
        # Embed query
        query_vector = await self.provider.embed_text(query)

        stmt = select(PaperChunk).where(PaperChunk.paper_id == paper_id)
        result = await self.db.execute(stmt)
        all_chunks = list(result.scalars().all())

        if not all_chunks:
            return []

        # Filter by section title if specified
        if section_filter:
            filtered = [
                c for c in all_chunks
                if c.metadata_info and section_filter.lower() in str(c.metadata_info.get("section_title", "")).lower()
            ]
            if filtered:
                all_chunks = filtered

        # Cosine similarity calculation
        scored_chunks = []
        for chunk in all_chunks:
            sim = 0.0
            if chunk.embedding and isinstance(chunk.embedding, list):
                sim = self._cosine_similarity(query_vector, chunk.embedding)
            scored_chunks.append((sim, chunk))

        scored_chunks.sort(key=lambda x: x[0], reverse=True)
        return [chunk for score, chunk in scored_chunks[:top_k]]

    @staticmethod
    def _cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
        if not vec_a or not vec_b or len(vec_a) != len(vec_b):
            return 0.0
        dot = sum(a * b for a, b in zip(vec_a, vec_b))
        norm_a = math.sqrt(sum(a * a for a in vec_a))
        norm_b = math.sqrt(sum(b * b for b in vec_b))
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot / (norm_a * norm_b)
