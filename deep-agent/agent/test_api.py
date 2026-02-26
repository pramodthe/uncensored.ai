import os
import time
import unittest
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient

from main import create_app


class FakeTool:
    def __init__(self, fn):
        self._fn = fn

    def invoke(self, payload):
        return self._fn(payload)


class DeepAgentApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(create_app())

    def test_health(self) -> None:
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "version": "2.0.0"})

    def test_search_success(self) -> None:
        calls: list[dict] = []

        def _invoke(payload: dict) -> dict:
            calls.append(payload)
            return {
                "query": "who is test",
                "results_text": "result body",
                "source": "venice_web_search",
                "model": "llama-3.3-70b",
            }

        with patch("main.web_search_venice", new=FakeTool(_invoke)):
            response = self.client.post("/search", json={"query": "who is test"})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["results_text"], "result body")
            self.assertEqual(calls, [{"query": "who is test"}])

    def test_search_failure_returns_500(self) -> None:
        def _invoke(_payload: dict) -> dict:
            raise RuntimeError("boom")

        with patch("main.web_search_venice", new=FakeTool(_invoke)):
            response = self.client.post("/search", json={"query": "x"})
            self.assertEqual(response.status_code, 500)
            self.assertIn("Web search failed", response.json()["detail"])

    def test_search_timeout_returns_504(self) -> None:
        def _invoke(_payload: dict) -> dict:
            time.sleep(0.2)
            return {"ok": True}

        with patch.dict(os.environ, {"API_REQUEST_TIMEOUT_SECONDS": "0.05"}):
            timeout_client = TestClient(create_app())
            with patch("main.web_search_venice", new=FakeTool(_invoke)):
                response = timeout_client.post("/search", json={"query": "x"})
                self.assertEqual(response.status_code, 504)
                self.assertIn("timed out", response.json()["detail"])

    def test_research_includes_timings(self) -> None:
        def _invoke(payload: dict) -> dict:
            return {
                "case_id": payload["case_id"],
                "topic": payload["topic"],
                "report": "ok",
                "queries_used": ["q1", "q2"],
                "web_results_count": 2,
                "search_results_summary": [{"query": "q1", "has_results": True}],
                "mode": "web_only",
                "budget_exhausted": False,
                "completed_searches": 2,
                "planned_searches": 2,
                "partial_results": False,
                "timings_ms": {"plan_queries": 10, "web_search_total": 20, "synthesis": 30},
            }

        payload = {"case_id": "case1", "topic": "what happened", "depth": 3}
        with patch("main.deep_research", new=FakeTool(_invoke)):
            response = self.client.post("/research", json=payload)
            self.assertEqual(response.status_code, 200)
            body = response.json()
            self.assertIn("timings_ms", body)
            self.assertIn("budget_exhausted", body)
            self.assertIn("completed_searches", body)
            self.assertIn("planned_searches", body)
            self.assertIn("partial_results", body)
            self.assertEqual(
                set(body["timings_ms"].keys()),
                {"plan_queries", "web_search_total", "synthesis"},
            )

    def test_insight_endpoint(self) -> None:
        def _invoke(payload: dict) -> dict:
            return {
                "case_id": payload["case_id"],
                "topic": payload["topic"],
                "question": payload.get("question", ""),
                "insight_report": "insight",
                "corpus_stats": {"documents_created": 1, "chunks_indexed": 2, "entities_extracted": 3, "entity_links": 1},
                "evidence_count": 2,
                "relationship_count": 1,
                "mode": "graph_rag",
                "queries_used": ["q1"],
                "timings_ms": {
                    "plan_queries": 10,
                    "web_search_total": 20,
                    "ingest_total": 30,
                    "query_case": 40,
                    "relationships": 50,
                    "synthesis": 60,
                },
            }

        payload = {"case_id": "case1", "topic": "what happened", "question": "focus?", "depth": 3}
        with patch("main.deep_insight", new=FakeTool(_invoke)):
            response = self.client.post("/insight", json=payload)
            self.assertEqual(response.status_code, 200)
            body = response.json()
            self.assertEqual(
                set(body["timings_ms"].keys()),
                {"plan_queries", "web_search_total", "ingest_total", "query_case", "relationships", "synthesis"},
            )

    @patch("main.Neo4jStore")
    def test_insight_graph_endpoint(self, mock_store_cls: Mock) -> None:
        mock_store = Mock()
        mock_store.get_graph_data.return_value = {"nodes": [{"id": "d1", "label": "doc", "type": "document"}], "edges": []}
        mock_store_cls.return_value = mock_store

        response = self.client.get("/insight/case1/graph?limit=100")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertIn("nodes", body)
        mock_store.get_graph_data.assert_called_once_with("case1", 100)
        mock_store.close.assert_called_once()


if __name__ == "__main__":
    unittest.main(verbosity=2)
