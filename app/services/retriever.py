"""RAG search over one office's document sections. Read-only SQL on rag.doc_embeddings.

Used by the department agent (a graph step) and by the chatbot (the search_office_documents tool).
"""

import logging
from typing import List

from sqlalchemy import text

from app.config import settings
from app.db.session import AsyncSessionLocal
from app.llm.embeddings import get_embedding

logger = logging.getLogger(__name__)

SEARCH_SQL = text(
    "SELECT content, 1 - (embedding <=> CAST(:query_vector AS vector)) AS score "
    "FROM rag.doc_embeddings WHERE office_id = :office_id "
    "ORDER BY embedding <=> CAST(:query_vector AS vector) LIMIT :top_k"
)


class Retriever:
    """Finds the document sections of an office closest in meaning to a query."""

    async def search(self, office_id: int, query: str) -> List[str]:
        """Returns up to SIMILARITY_TOP_K section texts whose cosine similarity passes the threshold."""
        if not query.strip():
            return []
        else:
            vector = await get_embedding(query, is_query=True)
            literal = "[" + ",".join(str(x) for x in vector) + "]"
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    SEARCH_SQL, {"query_vector": literal, "office_id": office_id, "top_k": settings.SIMILARITY_TOP_K}
                )
                rows = result.all()
            kept = [r.content for r in rows if r.score >= settings.SIMILARITY_THRESHOLD]
            logger.info("Retriever.search: office_id=%s found=%s kept=%s", office_id, len(rows), len(kept))
            return kept
