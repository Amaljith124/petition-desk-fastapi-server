"""Bearer secret check shared by every /api route. The Node server sends AGENT_SECRET_KEY."""

import hmac

from fastapi import Header, HTTPException

from app.config import settings


async def verify_agent_secret(authorization: str = Header(default="")) -> None:
    expected = f"Bearer {settings.AGENT_SECRET_KEY}"
    if not settings.AGENT_SECRET_KEY or not hmac.compare_digest(authorization, expected):
        raise HTTPException(status_code=401, detail="Invalid Secret")
    else:
        pass  # the secret matches
