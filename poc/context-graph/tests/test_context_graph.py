"""Pruebas de regresión del CSK Context Graph."""

import unittest
from pathlib import Path

from engine.python_extractor import extract_repository
from engine.import_resolver import resolve_imports
from engine.call_resolver import resolve_calls


ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "family_finance"


class TestContextGraph(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        extraction = extract_repository(SAMPLE)
        extraction = resolve_imports(extraction)
        cls.result = resolve_calls(extraction, SAMPLE)

    def test_no_extraction_errors(self):
        self.assertEqual(self.result["errors"], [])

    def test_contribution_service_exists(self):
        node_ids = {
            node["id"]
            for node in self.result["nodes"]
        }

        self.assertIn(
            "symbol:contribution_service.py:ContributionService",
            node_ids,
        )

    def test_import_contribution_rule(self):
        expected = {
            "source": "file:contribution_service.py",
            "target": "symbol:models.py:ContributionRule",
            "relation": "imports",
        }

        self.assertTrue(
            any(
                all(edge.get(key) == value for key, value in expected.items())
                and edge.get("resolved") is True
                for edge in self.result["edges"]
            )
        )

    def test_calculate_contribution_calls_get_percentage(self):
        self.assertTrue(
            any(
                edge.get("source")
                == "symbol:contribution_service.py:ContributionService.calculate_contribution"
                and edge.get("target")
                == "symbol:contribution_service.py:ContributionService.get_percentage"
                and edge.get("relation") == "calls"
                for edge in self.result["edges"]
            )
        )

    def test_personal_available_calls_contribution(self):
        self.assertTrue(
            any(
                edge.get("source")
                == "symbol:contribution_service.py:ContributionService.calculate_personal_available"
                and edge.get("target")
                == "symbol:contribution_service.py:ContributionService.calculate_contribution"
                and edge.get("relation") == "calls"
                for edge in self.result["edges"]
            )
        )


if __name__ == "__main__":
    unittest.main()