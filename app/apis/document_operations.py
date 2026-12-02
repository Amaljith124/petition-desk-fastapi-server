import logging

from fastapi import APIRouter, Response

from app.schemas.document_schemas import EmbedDocumentAPIResponse, EmbedDocumentData, EmbedDocumentRequest
from app.services.document_embedding_service import DocumentEmbeddingService
from app.tools.node_api import NodeApiError, NodeApiTools

logger = logging.getLogger(__name__)
api_router = APIRouter()


@api_router.post("/embed-document", tags=["Document"], response_model=EmbedDocumentAPIResponse)
async def embed_document(request: EmbedDocumentRequest, response: Response):
    """Split the office document on '---', embed each section and store the vectors."""
    if request.office_id <= 0:
        response.status_code = 400
        return EmbedDocumentAPIResponse(status="failed", status_code=400, error="office_id is a required field")
    else:
        pass  # input is valid
    try:
        async with NodeApiTools() as node:
            count = await DocumentEmbeddingService(node).process(request.office_id)
        response.status_code = 200
        return EmbedDocumentAPIResponse(status="success", status_code=200, data=EmbedDocumentData(sections=count))
    except ValueError as e:
        logger.error("embed_document: nothing to embed [office_id=%s]: %s", request.office_id, e)
        response.status_code = 400
        return EmbedDocumentAPIResponse(status="failed", status_code=400, error=str(e))
    except NodeApiError as e:
        logger.error("embed_document: Node server call failed [office_id=%s]: %s", request.office_id, e)
        response.status_code = 500
        return EmbedDocumentAPIResponse(status="error", status_code=500, error=f"NodeApiError: {e}")
    except Exception as e:
        logger.exception("embed_document: failed [office_id=%s]: %s", request.office_id, e)
        response.status_code = 500
        return EmbedDocumentAPIResponse(status="error", status_code=500, error=f"{type(e).__name__}: {e}")
