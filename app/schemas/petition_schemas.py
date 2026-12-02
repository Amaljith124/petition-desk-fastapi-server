from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.constants.data import URGENCIES


class PetitionRequest(BaseModel):
    petition_id: int
    model_config = ConfigDict(json_schema_extra={"example": {"petition_id": 12}})


class PetitionExtraction(BaseModel):
    """Structured output of Agent 1. Descriptions guide the model."""

    petitioner_name: str = Field(
        "", description="Full name of the person who wrote the petition. Empty string if not written."
    )
    petitioner_phone: str = Field("", description="Phone number as written, digits and + only. Empty string if absent.")
    petitioner_address: str = Field(
        "", description="Postal address of the petitioner as written. Empty string if absent."
    )
    petition_date: str = Field("", description="Date written on the petition, as written. Empty string if absent.")
    subject: str = Field(..., description="One-line subject of the petition in the petition's own language.")
    body_text: str = Field(
        ...,
        description="The full text of the petition, transcribed faithfully in its original language. Do not translate or summarise.",
    )
    language: str = Field("", description="Language of the petition in English, e.g. 'Malayalam', 'Hindi', 'English'.")
    legibility: str = Field("clear", description="'clear', 'partly_unclear' or 'unreadable'.")


class DepartmentOption(BaseModel):
    department_id: int
    name: str
    description: str = ""


class DepartmentDecision(BaseModel):
    """Structured output of Agent 2."""

    department_id: Optional[int] = Field(
        None, description="The id of the best department from the list given, or null when none fits."
    )
    category: str = Field(
        ..., description="Short category of the issue, e.g. 'Road repair', 'Pension delay', 'Water shortage'."
    )
    urgency: str = Field(
        ..., description=f"One of {URGENCIES}. URGENT only for danger to life, health or a legal deadline."
    )
    summary: str = Field(..., description="Two sentences in English summarising what the petitioner asks for.")
    confidence: float = Field(..., description="0 to 1: how sure you are about the department choice.")
    reasoning: str = Field(
        ..., description="One or two sentences saying why this department, citing the office document when it was used."
    )


class ExtractionAPIResponse(BaseModel):
    status: str
    status_code: int
    error: Optional[str] = None
    data: Optional[PetitionExtraction] = None


class RoutingAPIResponse(BaseModel):
    status: str
    status_code: int
    error: Optional[str] = None
    data: Optional[DepartmentDecision] = None
