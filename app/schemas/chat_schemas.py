from typing import Optional

from pydantic import BaseModel, ConfigDict


class ChatRequest(BaseModel):
    session_id: int
    office_id: int
    message: str
    cloud_key: Optional[str] = None
    model_config = ConfigDict(
        json_schema_extra={
            "example": {"session_id": 3, "office_id": 1, "message": "My street light is broken", "cloud_key": None}
        }
    )


class ChatData(BaseModel):
    reply: str
    petition_id: Optional[int] = None


class ChatAPIResponse(BaseModel):
    status: str
    status_code: int
    error: Optional[str] = None
    data: Optional[ChatData] = None
