"""Expand vector retrieval results with articles linked in Neo4j."""

from __future__ import annotations

import math
from typing import Iterable

try:
    from .retriever import RetrievedChunk, Retriever, build_source_ref, preprocess_query
except ImportError:
    from retriever import RetrievedChunk, Retriever, build_source_ref, preprocess_query


REFERENCE_QUERY = """
MATCH (seed:Article)
WHERE any(chunk_id IN seed.chunk_ids WHERE chunk_id IN $seed_chunk_ids)
MATCH (seed)-[:RENVOIE_A]-(neighbor:Article)
WITH DISTINCT neighbor
RETURN neighbor.chunk_ids AS chunk_ids
ORDER BY neighbor.id_article
LIMIT $max_articles
"""


def _cosine_similarity(left: Iterable[float], right: Iterable[float]) -> float:
    left_values = [float(value) for value in left]
    right_values = [float(value) for value in right]
    if len(left_values) != len(right_values):
        raise ValueError("Query and stored embedding dimensions do not match")
    dot = sum(a * b for a, b in zip(left_values, right_values))
    left_norm = math.sqrt(sum(value * value for value in left_values))
    right_norm = math.sqrt(sum(value * value for value in right_values))
    if left_norm == 0.0 or right_norm == 0.0:
        return 0.0
    return dot / (left_norm * right_norm)


def materialize_graph_hits(
    retriever: Retriever,
    question: str,
    base_hits: list[RetrievedChunk],
    linked_chunk_ids: Iterable[str],
) -> list[RetrievedChunk]:
    """Fetch linked passages from Chroma and append them after vector hits."""
    collection = getattr(retriever.store, "col", None)
    if collection is None:
        raise ValueError("Knowledge-graph expansion currently requires the Chroma backend")

    existing_ids = {hit.chunk_id for hit in base_hits}
    candidate_ids = list(dict.fromkeys(
        str(chunk_id) for chunk_id in linked_chunk_ids
        if chunk_id and str(chunk_id) not in existing_ids
    ))
    if not candidate_ids:
        return list(base_hits)

    query = preprocess_query(question, retriever.cfg)
    query_embedding = retriever.embedder.embed_query(query)
    records = collection.get(
        ids=candidate_ids,
        include=["documents", "metadatas", "embeddings"],
    )
    candidates = []
    for chunk_id, text, metadata, embedding in zip(
        records["ids"],
        records["documents"],
        records["metadatas"],
        records["embeddings"],
    ):
        if not text or embedding is None:
            continue
        candidates.append(
            (
                _cosine_similarity(query_embedding, embedding),
                chunk_id,
                text,
                metadata or {},
            )
        )

    candidates.sort(key=lambda item: (-item[0], item[1]))
    graph_hits = []
    for offset, (score, chunk_id, text, metadata) in enumerate(candidates, start=1):
        graph_metadata = dict(metadata)
        graph_metadata["retrieval_source"] = "knowledge_graph"
        graph_hits.append(
            RetrievedChunk(
                rank=len(base_hits) + offset,
                chunk_id=chunk_id,
                text=text,
                score=score,
                metadata=graph_metadata,
                source_ref=build_source_ref(graph_metadata),
            )
        )
    return [*base_hits, *graph_hits]


class Neo4jReferenceExpander:
    """Append passages from articles connected to vector hits by legal references."""

    def __init__(
        self,
        retriever: Retriever,
        uri: str,
        user: str,
        password: str,
        database: str = "neo4j",
        max_articles: int = 5,
    ) -> None:
        if max_articles < 1:
            raise ValueError("max_articles must be at least 1")
        if not password:
            raise ValueError("Set NEO4J_PASSWORD before enabling graph retrieval")

        try:
            from neo4j import GraphDatabase
            from neo4j.exceptions import AuthError, ServiceUnavailable
        except ImportError as error:
            raise RuntimeError(
                "Install Neo4j dependencies with "
                "`python -m pip install -r knowledge_graph/requirements.txt`"
            ) from error

        if getattr(retriever.cfg, "backend", "chroma") != "chroma":
            raise ValueError("Knowledge-graph expansion currently requires the Chroma backend")

        self.retriever = retriever
        self.max_articles = max_articles
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
        try:
            self.driver.verify_connectivity()
        except AuthError as error:
            self.driver.close()
            raise RuntimeError("Neo4j authentication failed; check NEO4J_USER and NEO4J_PASSWORD") from error
        except ServiceUnavailable as error:
            self.driver.close()
            raise RuntimeError(
                f"Neo4j is unavailable at {uri}; start the local database and check its Bolt port"
            ) from error
        self.session = self.driver.session(database=database)

    def close(self) -> None:
        self.session.close()
        self.driver.close()

    def __enter__(self) -> Neo4jReferenceExpander:
        return self

    def __exit__(self, _exc_type, _exc_value, _traceback) -> None:
        self.close()

    def augment(
        self,
        question: str,
        base_hits: list[RetrievedChunk],
    ) -> list[RetrievedChunk]:
        if not base_hits:
            return []

        seed_chunk_ids = [hit.chunk_id for hit in base_hits]
        rows = self.session.run(
            REFERENCE_QUERY,
            seed_chunk_ids=seed_chunk_ids,
            max_articles=self.max_articles,
        )
        linked_chunk_ids = [
            chunk_id
            for row in rows
            for chunk_id in (row["chunk_ids"] or [])
        ]
        return materialize_graph_hits(
            self.retriever,
            question,
            base_hits,
            linked_chunk_ids,
        )
