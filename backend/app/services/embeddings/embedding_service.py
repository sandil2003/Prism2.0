from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.models.models import PaperChunk
from app.providers.embeddings.embedding_provider import EmbeddingProvider
from app.services.chunking.smart_chunker import Chunk

class EmbeddingService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.provider = EmbeddingProvider()

    async def embed_and_store_chunks(self, paper_id: str, chunks: List[Chunk]) -> List[PaperChunk]:
        db_chunks = []
        for chunk in chunks:
            vector = await self.provider.embed_text(chunk.content)
            db_chunk = PaperChunk(
                paper_id=paper_id,
                chunk_index=chunk.chunk_index,
                content=chunk.content,
                token_count=chunk.token_count,
                embedding=vector,
                metadata_info={"section_title": chunk.section_title, **chunk.metadata}
            )
            self.db.add(db_chunk)
            db_chunks.append(db_chunk)

        await self.db.flush()
        return db_chunks
