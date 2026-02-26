import unittest
from unittest.mock import Mock
from unittest.mock import patch

import tools


class _FakeIngestor:
    last_instance = None

    def __init__(self):
        self.embed_texts_calls = 0
        _FakeIngestor.last_instance = self

    def chunk_text(self, text):
        return ["chunk-1", "chunk-2"]

    def embed_texts(self, texts):
        self.embed_texts_calls += 1
        return [[0.1], [0.2]]

    def extract_entities(self, _text):
        return [{"type": "name", "value": "John Doe", "confidence": 0.8}]


class _FakeStore:
    last_instance = None

    def __init__(self):
        self.upsert_chunks_bulk_calls = 0
        self.upsert_entity_mentions_bulk_calls = 0
        self.closed = False
        _FakeStore.last_instance = self

    def ensure_schema(self):
        raise AssertionError("ensure_schema should not be called in hot path")

    def upsert_case(self, _case_id):
        return None

    def upsert_document(self, **_kwargs):
        return None

    def upsert_chunks_bulk(self, **_kwargs):
        self.upsert_chunks_bulk_calls += 1

    def upsert_entity_mentions_bulk(self, **_kwargs):
        self.upsert_entity_mentions_bulk_calls += 1

    def auto_link_related_entities(self, _case_id):
        return 0

    def close(self):
        self.closed = True


class ToolsPerformanceTests(unittest.TestCase):
    def test_search_and_build_corpus_uses_bulk_paths_and_timings(self):
        with (
            patch("tools._venice_chat_json", return_value={"queries": ["q1", "q2"]}),
            patch("tools._venice_web_search", side_effect=["result1", "result2"]),
            patch("tools.DocumentIngestor", _FakeIngestor),
            patch("tools.Neo4jStore", _FakeStore),
        ):
            out = tools.search_and_build_corpus.invoke({
                "case_id": "case_perf",
                "topic": "topic",
                "num_searches": 2,
            })

        self.assertIn("timings_ms", out)
        self.assertIn("counts", out)
        self.assertEqual(set(out["timings_ms"].keys()), {"plan_queries", "web_search_total", "ingest_total"})

        store = _FakeStore.last_instance
        ingestor = _FakeIngestor.last_instance
        self.assertIsNotNone(store)
        self.assertIsNotNone(ingestor)
        self.assertGreaterEqual(store.upsert_chunks_bulk_calls, 1)
        self.assertGreaterEqual(store.upsert_entity_mentions_bulk_calls, 1)
        self.assertEqual(ingestor.embed_texts_calls, out["documents_created"])

    def test_deep_research_ultra_fast_planner_and_fields(self):
        def _search(_query, max_tokens=0):
            self.assertEqual(max_tokens, 1000)
            return "result"

        with (
            patch("tools._venice_web_search", side_effect=_search),
            patch("tools._venice_chat", return_value="report") as chat_mock,
            patch("tools._venice_chat_json", side_effect=AssertionError("LLM planner should not be used in ultra-fast mode")),
        ):
            out = tools.deep_research.invoke({"case_id": "c1", "topic": "topic", "depth": 3})

        self.assertEqual(out["mode"], "web_only")
        self.assertEqual(out["planned_searches"], 1)
        self.assertLessEqual(out["completed_searches"], out["planned_searches"])
        self.assertIn("budget_exhausted", out)
        self.assertIn("partial_results", out)
        self.assertEqual(set(out["timings_ms"].keys()), {"plan_queries", "web_search_total", "synthesis"})
        self.assertTrue(chat_mock.called)

    def test_deep_research_budget_enforcement_partial(self):
        with (
            patch("tools._run_web_searches_with_budget", return_value=([], 1, True)),
            patch("tools._venice_chat", return_value="report"),
        ):
            out = tools.deep_research.invoke({"case_id": "c2", "topic": "topic", "depth": 3})

        self.assertTrue(out["budget_exhausted"])
        self.assertTrue(out["partial_results"])
        self.assertLessEqual(out["completed_searches"], out["planned_searches"])

    def test_deep_research_partial_synthesis_with_some_success(self):
        results = ["ok"]

        def _search(_query, max_tokens=0):
            item = results.pop(0)
            if isinstance(item, Exception):
                raise item
            return item

        with (
            patch("tools._venice_web_search", side_effect=_search),
            patch("tools._venice_chat", return_value="report"),
        ):
            out = tools.deep_research.invoke({"case_id": "c3", "topic": "topic", "depth": 3})

        self.assertEqual(out["planned_searches"], 1)
        self.assertEqual(out["completed_searches"], 1)
        self.assertEqual(out["web_results_count"], 1)
        self.assertTrue(out["report"])

    def test_deep_research_depth_does_not_change_behavior(self):
        with (
            patch("tools._venice_web_search", side_effect=lambda *_args, **_kwargs: "result"),
            patch("tools._venice_chat", return_value="report"),
        ):
            out_low = tools.deep_research.invoke({"case_id": "c4", "topic": "topic", "depth": 1})
            out_high = tools.deep_research.invoke({"case_id": "c4", "topic": "topic", "depth": 5})

        self.assertEqual(out_low["planned_searches"], 1)
        self.assertEqual(out_high["planned_searches"], 1)
        self.assertEqual(out_low["queries_used"], out_high["queries_used"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
