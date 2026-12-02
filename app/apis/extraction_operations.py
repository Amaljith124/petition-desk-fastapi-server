import logging

from fastapi import APIRouter, Response

from app.llm.providers import StructuredOutputError
from app.schemas.petition_schemas import ExtractionAPIResponse, PetitionRequest
from app.services.extraction_agent import ExtractionAgent
from app.tools.node_api import NodeApiError, NodeApiTools

logger = logging.getLogger(__name__)
api_router = APIRouter()


@api_router.post("/extract-petition", tags=["Petition"], response_model=ExtractionAPIResponse)
async def extract_petition(request: PetitionRequest, response: Response):
    """Agent 1: read the petition image and save the extracted fields."""
    if request.petition_id <= 0:
        response.status_code = 400
        return ExtractionAPIResponse(status="failed", status_code=400, error="petition_id is a required field")
    else:
        pass  # input is valid
    try:
        async with NodeApiTools() as node:
            result = await ExtractionAgent(node).process(request.petition_id)
        response.status_code = 200
        return ExtractionAPIResponse(status="success", status_code=200, data=result)
    except StructuredOutputError as e:
        logger.error("extract_petition: model returned no valid result [petition_id=%s]: %s", request.petition_id, e)
        response.status_code = 502
        return ExtractionAPIResponse(status="error", status_code=502, error=str(e))
    except NodeApiError as e:
        logger.error("extract_petition: Node server call failed [petition_id=%s]: %s", request.petition_id, e)
        response.status_code = 500
        return ExtractionAPIResponse(status="error", status_code=500, error=f"NodeApiError: {e}")
    except Exception as e:
        logger.exception("extract_petition: failed [petition_id=%s]: %s", request.petition_id, e)
        response.status_code = 500
        return ExtractionAPIResponse(status="error", status_code=500, error=f"{type(e).__name__}: {e}")
