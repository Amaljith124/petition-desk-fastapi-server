"""DepartmentAgent validation step: a department id the model invented is dropped, a bad urgency becomes NORMAL.
No network: the node client, the model and the retriever are all fakes."""

import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from app.schemas.petition_schemas import DepartmentDecision
from app.services.department_agent import DepartmentAgent


def _decision(department_id, urgency="NORMAL", confidence=0.9) -> DepartmentDecision:
    return DepartmentDecision(
        department_id=department_id,
        category="Road repair",
        urgency=urgency,
        summary="Asks for a road repair.",
        confidence=confidence,
        reasoning="Roads belong to Public Works.",
    )


def _build_agent(decision: DepartmentDecision) -> DepartmentAgent:
    node = MagicMock()
    node.get_departments = AsyncMock(
        return_value=[
            {"departmentId": 1, "name": "Revenue", "description": "Land and taxes"},
            {"departmentId": 2, "name": "Public Works", "description": "Roads and bridges"},
        ]
    )
    fake_llm = MagicMock()
    fake_llm.ainvoke_structured = AsyncMock(return_value=decision)
    fake_retriever = MagicMock()
    fake_retriever.search = AsyncMock(return_value=[])  # no office document sections: no network
    with patch("app.services.department_agent.get_llm", return_value=fake_llm), patch(
        "app.services.department_agent.Retriever", return_value=fake_retriever
    ):
        return DepartmentAgent(node)


class DepartmentValidationTest(unittest.IsolatedAsyncioTestCase):
    async def test_unknown_department_id_is_dropped(self):
        agent = _build_agent(_decision(department_id=99))
        result = await agent.decide(1, "Broken road", "The road near my house is broken.")
        self.assertIsNone(result.department_id)
        self.assertEqual(result.confidence, 0.0)

    async def test_known_department_id_is_kept(self):
        agent = _build_agent(_decision(department_id=2))
        result = await agent.decide(1, "Broken road", "The road near my house is broken.")
        self.assertEqual(result.department_id, 2)
        self.assertAlmostEqual(result.confidence, 0.9)

    async def test_invalid_urgency_becomes_normal(self):
        agent = _build_agent(_decision(department_id=2, urgency="SOON"))
        result = await agent.decide(1, "Broken road", "The road near my house is broken.")
        self.assertEqual(result.urgency, "NORMAL")


if __name__ == "__main__":
    unittest.main()
