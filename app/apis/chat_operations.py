import logging

from fastapi import APIRouter, Response

from app.llm.providers import StructuredOutputError
from app.schemas.chat_schemas import ChatAPIResponse, ChatData, ChatRequest
from app.services.chatbot_agent import ChatbotAgent
from app.tools.node_api import NodeApiError, NodeApiTools

logger = logging.getLogger(__name__)
api_router = APIRouter()


@api_router.post("/chat", tags=["Chat"], response_model=ChatAPIResponse)
async def chat(request: ChatRequest, response: Response):
    """Answer one visitor message. May create a petition through the chatbot's tools."""
    if not request.message.strip():
        response.status_code = 400
        return ChatAPIResponse(
            status="failed", status_code=400, error="message is a required field and cannot be empty"
        )
    else:
        pass  # input is valid
    try:
        async with NodeApiTools() as node:
            agent = ChatbotAgent(node, request.office_id, request.session_id)
            reply = await agent.reply(request.message, request.cloud_key)
            petition_id = agent.toolbox.petition_id
        response.status_code = 200
        return ChatAPIResponse(status="success", status_code=200, data=ChatData(reply=reply, petition_id=petition_id))
    except StructuredOutputError as e:
        logger.error("chat: model returned no valid result [session_id=%s]: %s", request.session_id, e)
        response.status_code = 502
        return ChatAPIResponse(status="error", status_code=502, error=str(e))
    except NodeApiError as e:
        logger.error("chat: Node server call failed [session_id=%s]: %s", request.session_id, e)
        response.status_code = 500
        return ChatAPIResponse(status="error", status_code=500, error=f"NodeApiError: {e}")
    except Exception as e:
        logger.exception("chat: failed [session_id=%s]: %s", request.session_id, e)
        response.status_code = 500
        return ChatAPIResponse(status="error", status_code=500, error=f"{type(e).__name__}: {e}")
