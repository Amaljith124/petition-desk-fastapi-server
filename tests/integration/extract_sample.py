"""Runs Agent 1 against the real model on one uploaded petition image and prints the result. Nothing is saved.

Run:  python -m tests.integration.extract_sample <cloud_key>
Needs .env filled in (GOOGLE_API_KEY, NODE_API_URL, AGENT_SECRET_KEY) and the Node server running.
"""

import asyncio
import sys

from app.services.extraction_agent import ExtractionAgent
from app.tools.node_api import NodeApiTools


async def main(cloud_key: str) -> None:
    async with NodeApiTools() as node:
        result = await ExtractionAgent(node).read_image(cloud_key)
        print(result.model_dump_json(indent=2))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: python -m tests.integration.extract_sample <cloud_key>")
        sys.exit(1)
    else:
        asyncio.run(main(sys.argv[1]))
