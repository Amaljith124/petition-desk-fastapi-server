# app/apis/debug/router.py
from fastapi import APIRouter, Depends
from app.apis.security import verify_agent_secret

debug_api_router = APIRouter(dependencies=[Depends(verify_agent_secret)])


@debug_api_router.get("/ping", tags=["Debug"])
async def ping():
    return {"status": "success", "status_code": 200, "message": "pong"}
