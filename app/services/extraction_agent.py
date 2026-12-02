"""Agent 1: reads a petition image and extracts structured fields.

Flow (LangGraph): load_image -> extract -> (END). The graph state carries the image bytes' base64 and the result.
  process(petition_id): Node get_petition -> presigned image url -> download -> Gemini vision -> Node save_extraction.
  read_image(cloud_key): the same reading without saving (used by the chatbot to preview a petition).
Errors are raised; the API layer maps them.
"""

import base64
import logging
from typing import Optional, TypedDict

import aiohttp
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, StateGraph

from app.config import settings
from app.llm.providers import StructuredOutputError, get_llm
from app.prompts.extraction_prompt import get_extraction_prompt
from app.schemas.petition_schemas import PetitionExtraction
from app.tools.node_api import NodeApiTools
from app.utils.text_util import content_type_from_key

logger = logging.getLogger(__name__)


class ExtractionState(TypedDict):
    image_url: str
    content_type: str
    image_b64: str
    result: Optional[PetitionExtraction]


class ExtractionAgent:
    def __init__(self, node: NodeApiTools) -> None:
        self.node = node
        self.llm = get_llm(settings.EXTRACTION_MODEL)
        self.graph = self._build_graph()

    def _build_graph(self):
        """LangGraph nodes are defined here because they need the instance state (accepted exception in CLAUDE.md §3)."""

        async def load_image(state: ExtractionState) -> dict:
            async with aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=settings.NODE_REQUEST_TIMEOUT)
            ) as http:
                async with http.get(state["image_url"]) as response:
                    if response.status != 200:
                        raise RuntimeError(f"image download failed with HTTP {response.status}")
                    else:
                        body = await response.read()
            if len(body) > settings.MAX_IMAGE_BYTES:
                raise RuntimeError("image is larger than the allowed size")
            else:
                return {"image_b64": base64.b64encode(body).decode("ascii")}

        async def extract(state: ExtractionState) -> dict:
            message = HumanMessage(
                content=[
                    {"type": "text", "text": "Read this petition and fill the fields."},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{state['content_type']};base64,{state['image_b64']}"},
                    },
                ]
            )
            result = await self.llm.ainvoke_structured(
                PetitionExtraction, [SystemMessage(content=get_extraction_prompt()), message]
            )
            return {"result": result}

        graph = StateGraph(ExtractionState)
        graph.add_node("load_image", load_image)
        graph.add_node("extract", extract)
        graph.set_entry_point("load_image")
        graph.add_edge("load_image", "extract")
        graph.add_edge("extract", END)
        return graph.compile()

    async def _run(self, image_url: str, content_type: str) -> PetitionExtraction:
        final = await self.graph.ainvoke(
            {"image_url": image_url, "content_type": content_type, "image_b64": "", "result": None}
        )
        result = final["result"]
        if result is None:
            raise StructuredOutputError("extraction produced no result")
        elif result.legibility == "unreadable" or not result.body_text.strip():
            raise StructuredOutputError("the petition image could not be read")
        else:
            return result

    async def process(self, petition_id: int) -> PetitionExtraction:
        """Extracts and saves the fields of a stored petition."""
        data = await self.node.get_petition(petition_id)
        petition = data["petition"]
        logger.info("ExtractionAgent.process: reading petition [petition_id=%s]", petition_id)
        result = await self._run(data["imageUrl"], petition["contentType"])
        await self.node.save_extraction(petition_id, result.model_dump())
        return result

    async def read_image(self, cloud_key: str) -> PetitionExtraction:
        """Reads an uploaded image without saving anything."""
        image_url = await self.node.get_image_url(cloud_key)
        return await self._run(image_url, content_type_from_key(cloud_key))
