"""Pure text helpers."""

import re
from typing import List

from app.constants.data import SECTION_SEPARATOR_PATTERN, IMAGE_CONTENT_TYPES


def split_sections(document_text: str) -> List[str]:
    """Splits an office document into sections on lines containing only '---'. Empty sections are dropped."""
    parts = re.split(SECTION_SEPARATOR_PATTERN, document_text, flags=re.MULTILINE)
    return [p.strip() for p in parts if p.strip()]


def content_type_from_key(cloud_key: str) -> str:
    """'petitions/abc.png' -> 'image/png'. Unknown extensions default to JPEG."""
    extension = cloud_key.rsplit(".", 1)[-1].lower() if "." in cloud_key else ""
    return IMAGE_CONTENT_TYPES.get(extension, "image/jpeg")


def clamp_confidence(value: float) -> float:
    """Keeps a model-given confidence inside 0..1."""
    if value < 0:
        return 0.0
    elif value > 1:
        return 1.0
    else:
        return float(value)
