import logging

from fastapi import APIRouter, Response

from app.llm.providers import StructuredOutputError
from app.schemas.petition_schemas import PetitionRequest, RoutingAPIResponse
from app.services.department_agent import DepartmentAgent
from app.tools.node_api import NodeApiError, NodeApiTools

logger = logging.getLogger(__name__)
api_router = APIRouter()


@api_router.post("/match-department", tags=["Petition"], response_model=RoutingAPIResponse)
async def match_department(request: PetitionRequest, response: Response):
    """Agent 2: choose the department, urgency and summary of an extracted petition and save the routing."""
    if request.petition_id <= 0:
        response.status_code = 400
        return RoutingAPIResponse(status="failed", status_code=400, error="petition_id is a required field")
    else:
        pass  # input is valid
    try:
        async with NodeApiTools() as node:
            result = await DepartmentAgent(node).process(request.petition_id)
        response.status_code = 200
        return RoutingAPIResponse(status="success", status_code=200, data=result)
    except ValueError as e:
        logger.error("match_department: bad state [petition_id=%s]: %s", request.petition_id, e)
        response.status_code = 400
        return RoutingAPIResponse(status="failed", status_code=400, error=str(e))
    except StructuredOutputError as e:
        logger.error("match_department: model returned no valid result [petition_id=%s]: %s", request.petition_id, e)
        response.status_code = 502
        return RoutingAPIResponse(status="error", status_code=502, error=str(e))
    except NodeApiError as e:
        logger.error("match_department: Node server call failed [petition_id=%s]: %s", request.petition_id, e)
        response.status_code = 500
        return RoutingAPIResponse(status="error", status_code=500, error=f"NodeApiError: {e}")
    except Exception as e:
        logger.exception("match_department: failed [petition_id=%s]: %s", request.petition_id, e)
        response.status_code = 500
        return RoutingAPIResponse(status="error", status_code=500, error=f"{type(e).__name__}: {e}")
