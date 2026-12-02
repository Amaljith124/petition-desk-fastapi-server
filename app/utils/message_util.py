"""Helpers for LangChain message content."""

from typing import Any


def message_text(content: Any) -> str:
    """Gemini may return a string or a list of content parts; this always returns plain text."""
    if isinstance(content, str):
        return content
    elif isinstance(content, list):
        pieces = []
        for part in content:
            if isinstance(part, str):
                pieces.append(part)
            elif isinstance(part, dict) and part.get("type") == "text":
                pieces.append(part.get("text", ""))
            else:
                pass  # non-text parts (images, tool calls) carry no reply text
        return "".join(pieces).strip()
    else:
        return str(content)
