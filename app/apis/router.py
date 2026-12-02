from fastapi import APIRouter, Depends

from app.apis import chat_operations, document_operations, extraction_operations, routing_operations
from app.apis.security import verify_agent_secret

api_router = APIRouter(dependencies=[Depends(verify_agent_secret)])
api_router.include_router(extraction_operations.api_router)
api_router.include_router(routing_operations.api_router)
api_router.include_router(document_operations.api_router)
api_router.include_router(chat_operations.api_router)
