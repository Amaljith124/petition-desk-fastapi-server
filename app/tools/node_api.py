"""Client for the Node server's /api/agent/* routes (the owner of the database).

Use as an async context manager: `async with NodeApiTools() as node:`. One aiohttp session per object.
Typical order for a petition: get_petition -> (agent reads image) -> save_extraction -> get_departments -> save_routing.
Every method returns the `data` of the Node response, or raises NodeApiError with the Node message.
"""

import logging
from typing import Any, Dict, List, Optional

import aiohttp

from app.config import settings

logger = logging.getLogger(__name__)


class NodeApiError(Exception):
    """The Node server answered with a failure or could not be reached."""


class NodeApiTools:
    def __init__(self) -> None:
        self.base_url = settings.NODE_API_URL.rstrip("/") + "/api/agent"
        self._headers = {"Authorization": f"Bearer {settings.AGENT_SECRET_KEY}"}
        self._session: Optional[aiohttp.ClientSession] = None

    async def __aenter__(self) -> "NodeApiTools":
        self._session = aiohttp.ClientSession(
            headers=self._headers, timeout=aiohttp.ClientTimeout(total=settings.NODE_REQUEST_TIMEOUT)
        )
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        if self._session is not None:
            await self._session.close()
        else:
            pass  # never opened

    async def _post(self, path: str, body: Dict[str, Any]) -> Any:
        """One shared request method. Secrets are not logged."""
        if self._session is None:
            raise NodeApiError("NodeApiTools must be used with 'async with'")
        else:
            async with self._session.post(self.base_url + path, json=body) as response:
                payload = await response.json(content_type=None)
                if response.status >= 400 or payload.get("result") != "Success":
                    message = payload.get("message", f"HTTP {response.status}")
                    logger.error("NodeApiTools._post %s failed [status=%s]: %s", path, response.status, message)
                    raise NodeApiError(message)
                else:
                    return payload.get("data")

    async def get_petition(self, petition_id: int) -> Dict[str, Any]:
        """-> { petition, imageUrl }"""
        return await self._post("/petition/get", {"petitionId": petition_id})

    async def get_image_url(self, cloud_key: str) -> str:
        data = await self._post("/petition/get-image-url", {"cloudKey": cloud_key})
        return data["imageUrl"]

    async def save_extraction(self, petition_id: int, extraction: Dict[str, Any]) -> None:
        await self._post(
            "/petition/save-extraction",
            {
                "petitionId": petition_id,
                "petitionerName": extraction["petitioner_name"],
                "petitionerPhone": extraction["petitioner_phone"],
                "petitionerAddress": extraction["petitioner_address"],
                "petitionDate": extraction["petition_date"],
                "subject": extraction["subject"],
                "bodyText": extraction["body_text"],
                "language": extraction["language"],
                "raw": extraction,
            },
        )

    async def get_departments(self, office_id: int) -> List[Dict[str, Any]]:
        return await self._post("/office/get-departments", {"officeId": office_id})

    async def save_routing(self, petition_id: int, decision: Dict[str, Any]) -> None:
        await self._post(
            "/petition/save-routing",
            {
                "petitionId": petition_id,
                "departmentId": decision["department_id"],
                "category": decision["category"],
                "urgency": decision["urgency"],
                "summary": decision["summary"],
                "confidence": decision["confidence"],
                "reasoning": decision["reasoning"],
            },
        )

    async def get_document(self, office_id: int) -> Dict[str, Any]:
        return await self._post("/office/get-document", {"officeId": office_id})

    async def save_embeddings(self, office_id: int, sections: List[Dict[str, Any]]) -> int:
        data = await self._post("/office/save-embeddings", {"officeId": office_id, "sections": sections})
        return data["count"]

    async def get_session_logs(self, session_id: int) -> List[Dict[str, Any]]:
        return await self._post("/session/get-logs", {"sessionId": session_id})

    async def fill_identity(self, session_id: int, email: Optional[str], name: Optional[str]) -> None:
        await self._post("/session/fill-identity", {"sessionId": session_id, "email": email, "name": name})

    async def create_petition(self, office_id: int, cloud_key: str, content_type: str, email: str) -> int:
        data = await self._post(
            "/petition/create",
            {"officeId": office_id, "cloudKey": cloud_key, "contentType": content_type, "email": email},
        )
        return data["petitionId"]

    async def get_petition_status(self, petition_id: Optional[int], email: str) -> Dict[str, Any]:
        """petition_id None = list every petition of that email."""
        return await self._post("/petition/get-status", {"petitionId": petition_id, "email": email})
