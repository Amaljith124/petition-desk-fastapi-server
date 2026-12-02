from typing import Optional

from pydantic import BaseModel, ConfigDict


class EmbedDocumentRequest(BaseModel):
    office_id: int
    model_config = ConfigDict(json_schema_extra={"example": {"office_id": 1}})


class EmbedDocumentData(BaseModel):
    sections: int


class EmbedDocumentAPIResponse(BaseModel):
    status: str
    status_code: int
    error: Optional[str] = None
    data: Optional[EmbedDocumentData] = None
