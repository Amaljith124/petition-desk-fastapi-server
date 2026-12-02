"""Chatbot agent: a tool-calling LangGraph for the public visitor chat.

Graph: agent (Gemini with tools) -> tools (ToolNode) -> agent ... -> END when the model answers without a tool call.
History: the last CHAT_HISTORY_LIMIT messages of the session come from Node (the Node server has already stored the
newest visitor message, so it is replaced here by the real text plus the image hint).
The chatbot reuses Agent 1 and Agent 2 through ChatToolbox and can create a petition, which then follows the normal pipeline.
"""

import logging
from typing import Annotated, List, Optional, TypedDict

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langgraph.graph import END, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from app.config import settings
from app.constants.data import CHAT_HISTORY_LIMIT
from app.llm.providers import get_llm
from app.prompts.chatbot_prompt import get_chatbot_prompt
from app.tools.chat_tools import ChatToolbox
from app.tools.node_api import NodeApiTools
from app.utils.message_util import message_text

logger = logging.getLogger(__name__)


class ChatState(TypedDict):
    messages: Annotated[list, add_messages]


class ChatbotAgent:
    def __init__(self, node: NodeApiTools, office_id: int, session_id: int) -> None:
        self.node = node
        self.session_id = session_id
        self.toolbox = ChatToolbox(node, office_id, session_id)
        self.llm = get_llm(settings.CHATBOT_MODEL)
        self.graph = self._build_graph()

    def _build_graph(self):
        tools = self.toolbox.tools()
        model = self.llm.bind_tools(tools)

        async def agent(state: ChatState) -> dict:
            reply = await model.ainvoke([SystemMessage(content=get_chatbot_prompt())] + state["messages"])
            return {"messages": [reply]}

        def route(state: ChatState) -> str:
            last = state["messages"][-1]
            if getattr(last, "tool_calls", None):
                return "tools"
            else:
                return END

        graph = StateGraph(ChatState)
        graph.add_node("agent", agent)
        graph.add_node("tools", ToolNode(tools))
        graph.set_entry_point("agent")
        graph.add_conditional_edges("agent", route, {"tools": "tools", END: END})
        graph.add_edge("tools", "agent")
        return graph.compile()

    async def _history(self, message: str, cloud_key: Optional[str]) -> List[BaseMessage]:
        logs = await self.node.get_session_logs(self.session_id)
        previous = logs[:-1][-CHAT_HISTORY_LIMIT:]  # the last log is the message being answered
        history: List[BaseMessage] = [
            AIMessage(content=l["message"]) if l["isSystem"] else HumanMessage(content=l["message"]) for l in previous
        ]
        current = (
            message if not cloud_key else f"{message}\n\n[The visitor attached a petition image: cloud_key={cloud_key}]"
        )
        history.append(HumanMessage(content=current))
        return history

    async def reply(self, message: str, cloud_key: Optional[str]) -> str:
        """Answers one visitor message. Returns the reply text; `self.toolbox.petition_id` is set when a petition was submitted."""
        messages = await self._history(message, cloud_key)
        final = await self.graph.ainvoke(
            {"messages": messages}, config={"recursion_limit": settings.CHAT_MAX_STEPS * 2}
        )
        text = message_text(final["messages"][-1].content)
        logger.info(
            "ChatbotAgent.reply: answered [session_id=%s, petition_id=%s]", self.session_id, self.toolbox.petition_id
        )
        return text or "Sorry, I could not answer that. Could you rephrase?"
