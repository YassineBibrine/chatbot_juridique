from __future__ import annotations

import unittest
from types import SimpleNamespace

from knowledge_graph.load_to_neo4j import build_article_node_ids
from scripts.evaluate_rag_kg import context_metrics
from scripts.graph_retriever import materialize_graph_hits
from scripts.retriever import RetrievedChunk


class FakeCollection:
    def __init__(self) -> None:
        self.last_include = []
        self.records = {
            "graph-near": {
                "text": "linked passage closer to the question",
                "metadata": {"source_file": "law.txt", "article_number": "12"},
                "embedding": [0.8, 0.6],
            },
            "graph-far": {
                "text": "another linked passage",
                "metadata": {"source_file": "law.txt", "article_number": "13"},
                "embedding": [0.2, 0.98],
            },
        }

    def get(self, ids, include):
        self.last_include = include
        selected = [(chunk_id, self.records[chunk_id]) for chunk_id in ids if chunk_id in self.records]
        return {
            "ids": [chunk_id for chunk_id, _ in selected],
            "documents": [row["text"] for _, row in selected],
            "metadatas": [row["metadata"] for _, row in selected],
            "embeddings": [row["embedding"] for _, row in selected],
        }


class GraphRetrieverTests(unittest.TestCase):
    def setUp(self) -> None:
        self.retriever = SimpleNamespace(
            cfg=SimpleNamespace(lowercase=False, strip_accents=False, query_prefix=""),
            embedder=SimpleNamespace(
                embed_query=lambda query: [1.0, 0.0] if query == "question" else [0.0, 1.0]
            ),
            store=SimpleNamespace(col=FakeCollection()),
        )
        self.base_hit = RetrievedChunk(
            rank=1,
            chunk_id="seed",
            text="initial vector result",
            score=0.9,
            metadata={"source_file": "law.txt", "article_number": "11"},
        )

    def test_graph_passages_are_deduplicated_scored_and_appended(self) -> None:
        hits = materialize_graph_hits(
            self.retriever,
            "question",
            [self.base_hit],
            ["seed", "graph-far", "graph-near", "missing", "graph-near"],
        )

        self.assertEqual(
            [hit.chunk_id for hit in hits],
            ["seed", "graph-near", "graph-far"],
        )
        self.assertEqual([hit.rank for hit in hits], [1, 2, 3])
        self.assertEqual(hits[1].metadata["retrieval_source"], "knowledge_graph")
        self.assertAlmostEqual(hits[1].score, 0.8)
        self.assertIn("embeddings", self.retriever.store.col.last_include)

    def test_no_linked_chunks_preserves_the_original_hits(self) -> None:
        hits = materialize_graph_hits(self.retriever, "question", [self.base_hit], [])

        self.assertEqual(hits, [self.base_hit])

    def test_context_metrics_count_expected_source_coverage(self) -> None:
        expected = [
            {"source_file": "law.txt", "article_number": "11"},
            {"source_file": "law.txt", "article_number": "12"},
        ]
        hits = [
            self.base_hit,
            RetrievedChunk(
                rank=2,
                chunk_id="graph-near",
                text="linked passage",
                score=0.8,
                metadata={"source_file": "law.txt", "article_number": "12"},
            ),
        ]

        self.assertEqual(context_metrics(hits, expected), {"hit": 1.0, "recall": 1.0})

    def test_duplicate_law_article_numbers_keep_distinct_graph_nodes(self) -> None:
        articles = [
            {
                "article_id": "A10",
                "law_name": "Loi n° 02.24",
                "source_file": "same_source.txt",
                "article_number": "1",
            },
            {
                "article_id": "A99",
                "law_name": "Loi n° 02.24",
                "source_file": "same_source.txt",
                "article_number": "1",
            },
            {
                "article_id": "A11",
                "law_name": "Loi n° 02.24",
                "source_file": "same_source.txt",
                "article_number": "2",
            },
        ]

        node_ids = build_article_node_ids(articles)

        self.assertEqual(len(set(node_ids.values())), 3)
        self.assertTrue(node_ids["A10"].endswith("__A10"))
        self.assertTrue(node_ids["A99"].endswith("__A99"))
        self.assertEqual(node_ids["A11"], "loi_02_24_2")


if __name__ == "__main__":
    unittest.main()
