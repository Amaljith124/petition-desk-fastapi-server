# app/apis/operational_testing/router.py
import logging
from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel

from app.apis.security import verify_agent_secret
from app.services.extraction_agent import ExtractionAgent
from app.services.retriever import Retriever
from app.tools.node_api import NodeApiTools

logger = logging.getLogger(__name__)
operational_testing_api_router = APIRouter(dependencies=[Depends(verify_agent_secret)])


class OatReadImageRequest(BaseModel):
    cloud_key: str


class OatSearchRequest(BaseModel):
    office_id: int
    query: str


@operational_testing_api_router.post("/read-image", tags=["OAT"])
async def read_image(request: OatReadImageRequest, response: Response):
    """Runs Agent 1 on an uploaded image without saving anything."""
    try:
        async with NodeApiTools() as node:
            result = await ExtractionAgent(node).read_image(request.cloud_key)
        return {"status": "success", "status_code": 200, "data": result.model_dump()}
    except Exception as e:
        logger.exception("oat.read_image: failed [cloud_key=%s]: %s", request.cloud_key, e)
        response.status_code = 500
        return {"status": "error", "status_code": 500, "error": f"{type(e).__name__}: {e}"}


@operational_testing_api_router.post("/search", tags=["OAT"])
async def search(request: OatSearchRequest, response: Response):
    """Runs the RAG search for one office."""
    try:
        sections = await Retriever().search(request.office_id, request.query)
        return {"status": "success", "status_code": 200, "data": sections}
    except Exception as e:
        logger.exception("oat.search: failed [office_id=%s]: %s", request.office_id, e)
        response.status_code = 500
        return {"status": "error", "status_code": 500, "error": f"{type(e).__name__}: {e}"}
