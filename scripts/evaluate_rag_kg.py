"""Compare vector RAG context with context expanded through Neo4j references."""

from __future__ import annotations

import argparse
import json
import os
import time
from collections import defaultdict
from pathlib import Path

try:
    from .evaluate import is_match
    from .graph_retriever import Neo4jReferenceExpander
    from .retriever import RetrievalConfig, Retriever
    from .simple_chat import load_env_file
except ImportError:
    from evaluate import is_match
    from graph_retriever import Neo4jReferenceExpander
    from retriever import RetrievalConfig, Retriever
    from simple_chat import load_env_file


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TEST_SET = ROOT / "test_data" / "test_set_v2.json"
DEFAULT_REPORT = ROOT / "Retrieval_et_Tests" / "rag_kg_evaluation"


def context_metrics(hits, expected_sources: list[dict]) -> dict[str, float]:
    if not expected_sources:
        return {"hit": 0.0, "recall": 0.0}
    covered = {
        index
        for index, expected in enumerate(expected_sources)
        if any(is_match(hit, expected) for hit in hits)
    }
    return {
        "hit": float(bool(covered)),
        "recall": len(covered) / len(expected_sources),
    }


def aggregate(rows: list[dict], method: str) -> dict[str, float]:
    if not rows:
        return {"hit": 0.0, "recall": 0.0, "mean_context_chunks": 0.0}
    return {
        "hit": sum(row[method]["hit"] for row in rows) / len(rows),
        "recall": sum(row[method]["recall"] for row in rows) / len(rows),
        "mean_context_chunks": (
            sum(row[f"{method}_context_chunks"] for row in rows) / len(rows)
        ),
    }


def make_report(
    results: list[dict],
    test_set_path: Path,
    scored_count: int,
    total_count: int,
    top_k: int,
    max_articles: int,
    average_vector_ms: float,
    average_graph_ms: float,
) -> str:
    scored = [row for row in results if row["expected_sources"]]
    categories: dict[str, list[dict]] = defaultdict(list)
    for row in scored:
        categories[row["category"] or "non classé"].append(row)

    baseline = aggregate(scored, "vector")
    augmented = aggregate(scored, "rag_kg")
    helped = [
        row for row in scored
        if row["rag_kg"]["recall"] > row["vector"]["recall"]
    ]
    fully_recovered = [
        row for row in scored
        if row["vector"]["hit"] == 0.0 and row["rag_kg"]["hit"] == 1.0
    ]
    out_of_scope = [row for row in results if not row["expected_sources"]]

    lines = [
        "# Évaluation retrieval : RAG vectoriel vs RAG + Knowledge Graph",
        "",
        "## Méthode",
        "",
        f"- Jeu de test : `{test_set_path}` "
        f"({total_count} questions, {scored_count} avec sources attendues, "
        f"{total_count - scored_count} hors corpus).",
        f"- Baseline : top-{top_k} passages BGE-M3/Chroma.",
        f"- RAG + KG : mêmes passages, complétés par les chunks d'au plus "
        f"{max_articles} articles reliés par `RENVOIE_A` dans Neo4j.",
        "- Les sources attendues sont vérifiées par nom de fichier et numéro d'article.",
        "- Comme le KG ajoute des passages, la taille du contexte varie. "
        "Les résultats mesurent la couverture du contexte, pas une comparaison "
        "à budget de tokens identique.",
        "",
        "## Résultats globaux",
        "",
        "| Méthode | Passages moyens | Hit (au moins une source) | Recall des sources |",
        "|---|---:|---:|---:|",
        f"| RAG vectoriel top-{top_k} | {baseline['mean_context_chunks']:.2f} | "
        f"{baseline['hit']:.1%} | {baseline['recall']:.1%} |",
        f"| RAG + KG | {augmented['mean_context_chunks']:.2f} | "
        f"{augmented['hit']:.1%} | {augmented['recall']:.1%} |",
        "",
        f"- Questions où le KG augmente le recall : **{len(helped)}**.",
        f"- Questions où le KG retrouve une source alors que la baseline "
        f"n'en avait aucune : **{len(fully_recovered)}**.",
        f"- Temps moyen par question : RAG **{average_vector_ms:.1f} ms** ; "
        f"expansion Neo4j et récupération des chunks **{average_graph_ms:.1f} ms**.",
        "",
        "## Résultats par catégorie",
        "",
        "| Catégorie | Questions | Hit RAG | Hit RAG + KG | Recall RAG | Recall RAG + KG |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for category, category_rows in sorted(categories.items()):
        base = aggregate(category_rows, "vector")
        graph = aggregate(category_rows, "rag_kg")
        lines.append(
            f"| {category} | {len(category_rows)} | {base['hit']:.1%} | "
            f"{graph['hit']:.1%} | {base['recall']:.1%} | {graph['recall']:.1%} |"
        )

    lines.extend(["", "## Questions aidées par le KG", ""])
    if helped:
        for row in helped:
            lines.append(
                f"- **{row['id']}** ({row['category']}) : recall "
                f"{row['vector']['recall']:.0%} → {row['rag_kg']['recall']:.0%}; "
                f"articles ajoutés : {', '.join(row['graph_articles']) or 'aucun'}."
            )
    else:
        lines.append("Aucune source attendue supplémentaire n'a été retrouvée par le KG.")

    lines.extend(
        [
            "",
            "## Limites de cette évaluation",
            "",
            "- Ce test évalue la récupération des passages, pas la justesse des réponses générées.",
            "- Les passages ajoutés augmentent la longueur du contexte ; une comparaison "
            "à budget fixe de tokens reste à faire.",
            "- Les questions hors corpus sont exclues des mesures Hit/Recall ; "
            "le KG ne constitue pas un détecteur de questions hors périmètre.",
            "- Les relations `RENVOIE_A` proviennent d'une validation automatique "
            "partielle et doivent rester soumises à une vérification juridique humaine.",
            "- Certaines métadonnées source regroupent plusieurs textes sous un même titre ; "
            "les identifiants d'articles sont disambiguïsés, mais les titres doivent être audités.",
            "- Pour l'évaluation finale du chatbot, tester aussi les réponses et citations "
            "sur les mêmes questions, notamment les délais et conditions.",
            "",
            f"Questions hors corpus observées : **{len(out_of_scope)}**.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compare vector RAG with one-hop Neo4j reference expansion."
    )
    parser.add_argument("--test-set", type=Path, default=DEFAULT_TEST_SET)
    parser.add_argument("--db", type=Path, default=ROOT / "vector_store" / "chroma_db")
    parser.add_argument("--collection", default="code_travail_bge_m3")
    parser.add_argument("--model", default="BAAI/bge-m3")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--kg-max-articles", type=int, default=5)
    parser.add_argument("--out", type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args()
    if args.top_k < 1:
        parser.error("--top-k must be at least 1")
    if args.kg_max_articles < 1:
        parser.error("--kg-max-articles must be at least 1")

    load_env_file(ROOT / ".env")
    password = os.environ.get("NEO4J_PASSWORD", "")
    if not password:
        raise SystemExit(
            "Définissez NEO4J_PASSWORD dans votre session PowerShell ou dans le fichier local .env."
        )

    test_set = json.loads(args.test_set.read_text(encoding="utf-8-sig"))
    config = RetrievalConfig(
        db_path=str(args.db),
        collection=args.collection,
        model_name=args.model,
    )
    retriever = Retriever(config)
    results = []
    vector_seconds = 0.0
    graph_seconds = 0.0

    with Neo4jReferenceExpander(
        retriever,
        uri=os.environ.get("NEO4J_URI", "bolt://127.0.0.1:7687"),
        user=os.environ.get("NEO4J_USER", "neo4j"),
        password=password,
        database=os.environ.get("NEO4J_DATABASE", "neo4j"),
        max_articles=args.kg_max_articles,
    ) as graph:
        for item in test_set:
            start = time.perf_counter()
            vector_hits = retriever.retrieve(item["question"], k=args.top_k)
            vector_seconds += time.perf_counter() - start

            start = time.perf_counter()
            graph_hits = graph.augment(item["question"], vector_hits)
            graph_seconds += time.perf_counter() - start
            added_hits = graph_hits[len(vector_hits):]
            expected = item.get("expected_sources") or []
            results.append(
                {
                    "id": item.get("id"),
                    "question": item["question"],
                    "category": item.get("category", ""),
                    "expected_sources": expected,
                    "vector": context_metrics(vector_hits, expected),
                    "rag_kg": context_metrics(graph_hits, expected),
                    "vector_context_chunks": len(vector_hits),
                    "rag_kg_context_chunks": len(graph_hits),
                    "graph_articles": sorted(
                        {
                            f"{hit.metadata.get('source_file', '')} "
                            f"Art. {hit.metadata.get('article_number', '')}".strip()
                            for hit in added_hits
                        }
                    ),
                }
            )

    scored_count = sum(bool(item.get("expected_sources")) for item in test_set)
    report = make_report(
        results,
        args.test_set,
        scored_count,
        len(test_set),
        args.top_k,
        args.kg_max_articles,
        vector_seconds * 1000 / len(test_set),
        graph_seconds * 1000 / len(test_set),
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.with_suffix(".md").write_text(report, encoding="utf-8")
    args.out.with_suffix(".json").write_text(
        json.dumps(
            {
                "test_set": str(args.test_set),
                "top_k": args.top_k,
                "kg_max_articles": args.kg_max_articles,
                "scored_questions": scored_count,
                "total_questions": len(test_set),
                "results": results,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(report)
    print(f"Rapports enregistrés : {args.out.with_suffix('.md')} et {args.out.with_suffix('.json')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
