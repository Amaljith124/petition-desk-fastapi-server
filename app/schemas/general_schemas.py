from typing import Optional

from pydantic import BaseModel


class GeneralAPIResponse(BaseModel):
    """Every response body carries status ('success' | 'failed' | 'error') and status_code; the HTTP status matches."""

    status: str
    status_code: int
    message: Optional[str] = None
    error: Optional[str] = None
