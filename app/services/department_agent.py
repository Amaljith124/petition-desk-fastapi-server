"""Agent 2: decides the department, urgency, summary and confidence of a petition.

Flow (LangGraph): retrieve -> classify -> validate -> (END).
  retrieve: RAG over the office documents with the petition subject and text.
  classify: Gemini structured output over the department list and the retrieved context.
  validate: a department id the model invented is dropped (confidence forced to 0), urgency and confidence are normalised.
  process(petition_id): load the petition from Node, decide, save the routing.
  decide(office_id, subject, body_text): decide without saving (used by the chatbot).
"""

import logging
from typing import List, Optional, TypedDict

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, StateGraph

from app.config import settings
from app.constants.data import DEFAULT_URGENCY, URGENCIES
from app.llm.providers import get_llm
from app.prompts.department_prompt import get_department_prompt
from app.schemas.petition_schemas import DepartmentDecision, DepartmentOption
from app.services.retriever import Retriever
from app.tools.node_api import NodeApiTools
from app.utils.text_util import clamp_confidence

logger = logging.getLogger(__name__)


class DepartmentState(TypedDict):
    office_id: int
    subject: str
    body_text: str
    departments: List[DepartmentOption]
    context: str
    decision: Optional[DepartmentDecision]


class DepartmentAgent:
    def __init__(self, node: NodeApiTools) -> None:
        self.node = node
        self.llm = get_llm(settings.DEPARTMENT_MODEL)
        self.retriever = Retriever()
        self.graph = self._build_graph()

    def _build_graph(self):
        async def retrieve(state: DepartmentState) -> dict:
            sections = await self.retriever.search(
                state["office_id"], f"{state['subject']}\n{state['body_text']}"[:2000]
            )
            return {"context": "\n\n---\n\n".join(sections)}

        async def classify(state: DepartmentState) -> dict:
            listing = "\n".join(f"- id {d.department_id}: {d.name}. {d.description}" for d in state["departments"])
            human = HumanMessage(content=f"Subject: {state['subject']}\n\nPetition text:\n{state['body_text']}")
            decision = await self.llm.ainvoke_structured(
                DepartmentDecision, [SystemMessage(content=get_department_prompt(listing, state["context"])), human]
            )
            return {"decision": decision}

        async def validate(state: DepartmentState) -> dict:
            decision = state["decision"]
            valid_ids = {d.department_id for d in state["departments"]}
            if decision.department_id is not None and decision.department_id not in valid_ids:
                logger.warning(
                    "DepartmentAgent.validate: model returned unknown department_id=%s, dropping it",
                    decision.department_id,
                )
                decision.department_id = None
                decision.confidence = 0.0
            else:
                pass  # the department id is one of the offered ones, or null
            decision.confidence = clamp_confidence(decision.confidence)
            if decision.urgency not in URGENCIES:
                decision.urgency = DEFAULT_URGENCY
            else:
                pass  # urgency already valid
            return {"decision": decision}

        graph = StateGraph(DepartmentState)
        graph.add_node("retrieve", retrieve)
        graph.add_node("classify", classify)
        graph.add_node("validate", validate)
        graph.set_entry_point("retrieve")
        graph.add_edge("retrieve", "classify")
        graph.add_edge("classify", "validate")
        graph.add_edge("validate", END)
        return graph.compile()

    async def decide(self, office_id: int, subject: str, body_text: str) -> DepartmentDecision:
        raw = await self.node.get_departments(office_id)
        departments = [
            DepartmentOption(department_id=d["departmentId"], name=d["name"], description=d["description"]) for d in raw
        ]
        final = await self.graph.ainvoke(
            {
                "office_id": office_id,
                "subject": subject,
                "body_text": body_text,
                "departments": departments,
                "context": "",
                "decision": None,
            }
        )
        return final["decision"]

    async def process(self, petition_id: int) -> DepartmentDecision:
        """Routes a stored petition. Needs the extraction (silver) to exist."""
        data = await self.node.get_petition(petition_id)
        petition = data["petition"]
        if not petition.get("bodyText"):
            raise ValueError("the petition has not been extracted yet")
        else:
            decision = await self.decide(petition["officeId"], petition.get("subject") or "", petition["bodyText"])
            await self.node.save_routing(petition_id, decision.model_dump())
            logger.info(
                "DepartmentAgent.process: routed [petition_id=%s, department_id=%s, confidence=%.2f]",
                petition_id,
                decision.department_id,
                decision.confidence,
            )
            return decision
