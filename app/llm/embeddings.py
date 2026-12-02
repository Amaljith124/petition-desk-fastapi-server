"""Embeddings through the google-genai SDK (768 dimensions, cosine distance in pgvector)."""

from functools import lru_cache
from typing import List

from google import genai
from google.genai import types

from app.config import settings


@lru_cache
def get_embedding_client() -> genai.Client:
    return genai.Client(api_key=settings.GOOGLE_API_KEY)


async def get_embeddings_batch(texts: List[str], is_query: bool = False) -> List[List[float]]:
    """Embeds texts in batches. Documents and queries use different task types for better retrieval."""
    client = get_embedding_client()
    task = "RETRIEVAL_QUERY" if is_query else "RETRIEVAL_DOCUMENT"
    vectors: List[List[float]] = []
    for start in range(0, len(texts), settings.EMBEDDING_BATCH_SIZE):
        batch = texts[start : start + settings.EMBEDDING_BATCH_SIZE]
        result = await client.aio.models.embed_content(
            model=settings.EMBEDDING_MODEL,
            contents=batch,
            config=types.EmbedContentConfig(task_type=task, output_dimensionality=settings.EMBEDDING_DIMENSIONS),
        )
        vectors.extend([list(e.values) for e in result.embeddings])
    return vectors


async def get_embedding(text: str, is_query: bool = False) -> List[float]:
    return (await get_embeddings_batch([text], is_query=is_query))[0]
