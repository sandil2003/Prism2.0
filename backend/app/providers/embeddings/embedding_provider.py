import random
from typing import List
from app.core.config import settings
from app.core.logging import logger

class EmbeddingProvider:
    """Embedding Provider supporting OpenAI embeddings and fallback deterministic vector generation."""

    def __init__(self, provider: str = settings.EMBEDDING_PROVIDER, api_key: str = settings.EMBEDDING_API_KEY):
        self.provider = provider.lower()
        self.api_key = api_key
        self.dimension = settings.EMBEDDING_DIMENSION

    async def embed_text(self, text: str) -> List[float]:
        if self.provider == "openai" and self.api_key and self.api_key != "mock_key":
            try:
                from langchain_openai import OpenAIEmbeddings
                embedder = OpenAIEmbeddings(model=settings.EMBEDDING_MODEL, api_key=self.api_key)
                return await embedder.aembed_query(text)
            except Exception as e:
                logger.error(f"OpenAI Embedding error: {e}. Falling back to pseudo-vector.")
        
        # Fallback deterministic pseudo-embedding based on hash of text
        hash_seed = sum(ord(c) for c in text[:200])
        random.seed(hash_seed)
        vec = [random.uniform(-1.0, 1.0) for _ in range(self.dimension)]
        norm = sum(x**2 for x in vec) ** 0.5
        return [x / norm for x in vec]

    async def embed_batch(self, texts: List[str]) -> List[List[float]]:
        return [await self.embed_text(t) for t in texts]
