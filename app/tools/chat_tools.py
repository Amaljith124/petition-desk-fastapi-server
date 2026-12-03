"""LangChain tools for the chatbot. One ChatToolbox per visitor message.

Tools: search_office_documents (RAG), read_petition_image, suggest_department, submit_petition,
get_petition_status, save_visitor_details. submit_petition is the only one that writes a petition; everything
after submission (extraction, routing, assignment, decision) is the same pipeline as the web upload.
"""

import logging
from typing import List, Optional

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from app.services.department_agent import DepartmentAgent
from app.services.extraction_agent import ExtractionAgent
from app.services.retriever import Retriever
from app.tools.node_api import NodeApiError, NodeApiTools
from app.utils.text_util import content_type_from_key

logger = logging.getLogger(__name__)


class SearchArgs(BaseModel):
    query: str = Field(..., description="What to look up in this office's documents, in plain words.")


class ReadImageArgs(BaseModel):
    cloud_key: str = Field(..., description="The cloud_key of the image the visitor attached.")


class SuggestDepartmentArgs(BaseModel):
    subject: str = Field(..., description="Subject of the petition.")
    body_text: str = Field(..., description="Full text of the petition.")


class SubmitArgs(BaseModel):
    email: str = Field(..., description="The visitor's email, needed to follow up. Ask for it if you do not have it.")
    cloud_key: str = Field(..., description="The cloud_key of the petition image to submit.")


class StatusArgs(BaseModel):
    petition_id: Optional[int] = Field(
        None, description="Petition number the visitor was given. Leave empty if they do not know it."
    )
    email: str = Field(..., description="The email the petition was submitted with.")


class DetailsArgs(BaseModel):
    email: Optional[str] = Field(None, description="Visitor's email if they stated it.")
    name: Optional[str] = Field(None, description="Visitor's name if they stated it.")


class ChatToolbox:
    """Holds the request context and exposes the tools. `petition_id` is set when a petition was submitted."""

    def __init__(self, node: NodeApiTools, office_id: int, session_id: int) -> None:
        self.node = node
        self.office_id = office_id
        self.session_id = session_id
        self.petition_id: Optional[int] = None

    async def search_office_documents(self, query: str) -> str:
        sections = await Retriever().search(self.office_id, query)
        if not sections:
            return "No relevant information found in the office documents."
        else:
            return "\n\n---\n\n".join(sections)

    async def read_petition_image(self, cloud_key: str) -> str:
        if not cloud_key.startswith("petitions/"):
            return "Cannot read: that is not a valid image reference. Ask the visitor to attach the photo again."
        extraction = await ExtractionAgent(self.node).read_image(cloud_key)
        return (
            f"Subject: {extraction.subject}\nPetitioner: {extraction.petitioner_name}\n"
            f"Language: {extraction.language}\nLegibility: {extraction.legibility}\nText:\n{extraction.body_text}"
        )

    async def suggest_department(self, subject: str, body_text: str) -> str:
        decision = await DepartmentAgent(self.node).decide(self.office_id, subject, body_text)
        return (
            f"Department id: {decision.department_id}; category: {decision.category}; urgency: {decision.urgency}; "
            f"confidence: {decision.confidence:.2f}. {decision.reasoning}"
        )

    async def submit_petition(self, email: str, cloud_key: str) -> str:
        if not cloud_key.startswith("petitions/"):
            return (
                "Cannot submit: that is not a valid image reference. Use the exact cloud_key from the visitor's "
                "attachment message (it starts with 'petitions/'). If it is missing, ask the visitor to attach the photo again."
            )
        self.petition_id = await self.node.create_petition(
            self.office_id, cloud_key, content_type_from_key(cloud_key), email
        )
        await self.node.fill_identity(self.session_id, email, None)
        return f"Petition submitted. Petition number: {self.petition_id}. It is now being read and routed to the right department."

    async def get_petition_status(self, email: str, petition_id: Optional[int] = None) -> str:
        try:
            info = await self.node.get_petition_status(petition_id, email)
        except NodeApiError as e:
            logger.info("get_petition_status: no match [petition_id=%s]: %s", petition_id, e)
            return (
                "No petition was found for that number and email. Tell the visitor to check both, "
                "and do not reveal anything about any petition."
            )
        if "petitions" in info:
            listing = [
                f"#{p['petitionId']}: {p['subject'] or 'no subject yet'} - {p['status']} ({str(p['date'])[:10]})"
                for p in info["petitions"]
            ]
            return "Petitions submitted with this email:\n" + "\n".join(listing)
        lines = [f"{h['date']}: {h['action']} {h['note']}".strip() for h in info["history"]]
        return f"Petition {info['petitionId']} is {info['status']}. Subject: {info['subject']}.\n" + "\n".join(lines)

    async def save_visitor_details(self, email: Optional[str] = None, name: Optional[str] = None) -> str:
        await self.node.fill_identity(self.session_id, email, name)
        return "Saved."

    def tools(self) -> List[StructuredTool]:
        return [
            StructuredTool.from_function(
                coroutine=self.search_office_documents,
                name="search_office_documents",
                args_schema=SearchArgs,
                description="Search this office's documents (services, procedures, contacts, departments) for facts to answer a question.",
            ),
            StructuredTool.from_function(
                coroutine=self.read_petition_image,
                name="read_petition_image",
                args_schema=ReadImageArgs,
                description="Read the text of an attached petition image so you can show it to the visitor for confirmation. Does not submit anything.",
            ),
            StructuredTool.from_function(
                coroutine=self.suggest_department,
                name="suggest_department",
                args_schema=SuggestDepartmentArgs,
                description="Find which department should handle a petition. Tell the visitor the result; a human officer makes the final decision later.",
            ),
            StructuredTool.from_function(
                coroutine=self.submit_petition,
                name="submit_petition",
                args_schema=SubmitArgs,
                description="Submit the attached petition image. Only call after the visitor confirmed they want to submit and gave an email.",
            ),
            StructuredTool.from_function(
                coroutine=self.get_petition_status,
                name="get_petition_status",
                args_schema=StatusArgs,
                description="Look up petition status. Needs the email the petition was submitted with. With the petition number you get the full history; without it you get a list of all petitions for that email.",
            ),
            StructuredTool.from_function(
                coroutine=self.save_visitor_details,
                name="save_visitor_details",
                args_schema=DetailsArgs,
                description="Remember the visitor's name or email when they tell you.",
            ),
        ]
