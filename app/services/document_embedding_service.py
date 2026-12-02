"""Turns an office document into vectors: fetch text from Node -> split on '---' -> embed -> send back for storage."""

import logging

from app.llm.embeddings import get_embeddings_batch
from app.tools.node_api import NodeApiTools
from app.utils.text_util import split_sections

logger = logging.getLogger(__name__)


class DocumentEmbeddingService:
    def __init__(self, node: NodeApiTools) -> None:
        self.node = node

    async def process(self, office_id: int) -> int:
        """Returns the number of sections stored. Raises ValueError when the office has no usable document."""
        doc = await self.node.get_document(office_id)
        sections = split_sections(doc["documentText"]) if doc else []
        if not sections:
            raise ValueError("the office has no document sections to embed")
        else:
            vectors = await get_embeddings_batch(sections)
            payload = [{"sectionIndex": i, "content": text, "embedding": vectors[i]} for i, text in enumerate(sections)]
            count = await self.node.save_embeddings(office_id, payload)
            logger.info(
                "DocumentEmbeddingService.process: stored sections [office_id=%s, sections=%s]", office_id, count
            )
            return count
