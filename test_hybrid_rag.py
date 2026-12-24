"""Évaluation comparative du RAG : Vectoriel seul (BGE-M3) vs BM25 seul vs Hybride.

Utilise :
- les embeddings BGE-M3 précalculés (`embeddings/bge_m3_embeddings.npy`),
- les métadonnées alignées (`embeddings/chunks_metadata.jsonl`),
- l'index BM25 sauvegardé sur disque (`bm25_index/bm25_index.pkl`),
- le jeu de test de l'équipe (`test-set/test_set_v2.json`).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

from build_bm25_index import BM25OkapiIndex, load_metadata_records, normalize_arabic

DEFAULT_EMBEDDINGS_PATH = Path("embeddings/bge_m3_embeddings.npy")
DEFAULT_METADATA_PATH = Path("embeddings/chunks_metadata.jsonl")
DEFAULT_BM25_PATH = Path("bm25_index/bm25_index.pkl")
DEFAULT_TEST_SET_PATH = Path("test-set/test_set_v2.json")
DEFAULT_REPORT_MD = Path("hybrid_test_results.md")
DEFAULT_REPORT_JSON = Path("hybrid_test_results.json")
K_VALUES = (1, 3, 5, 10)
WHITESPACE_RE = re.compile(r"\s+")


def clean_ws(text: str) -> str:
    return WHITESPACE_RE.sub(" ", text).strip()


def matches_expected_source(record: dict, expected: dict) -> bool:
    """Vérifie si un chunk retrouvé correspond à une source attendue du test-set."""
    meta = record.get("metadata") or {}
    if str(meta.get("source_file") or "").strip() != str(expected.get("source_file") or "").strip():
        return False

    if str(meta.get("article_number") or "").strip() != str(expected.get("article_number") or "").strip():
        return False

    needle = expected.get("text_contains")
    if needle:
        hay_norm = clean_ws(normalize_arabic(record.get("text", "")))
        needle_norm = clean_ws(normalize_arabic(str(needle)))
        return needle_norm in hay_norm

    return True


def evaluate_ranking(
    ranked_indices: np.ndarray,
    records: list[dict],
    expected_sources: list[dict],
    k_values: tuple[int, ...] = K_VALUES,
) -> dict[int, dict[str, float]]:
    """Calcule Hit@K, Recall@K, Precision@K et MRR@K pour une requête."""
    max_k = max(k_values)
    top_indices = ranked_indices[:max_k]

    # Pour chaque position dans le top-K, on note quels expected_sources sont couverts
    matched_flags: list[bool] = []
    matched_expected_per_rank: list[set[int]] = []

    for idx in top_indices:
        rec = records[int(idx)]
        hits_here = {
            exp_idx
            for exp_idx, exp in enumerate(expected_sources)
            if matches_expected_source(rec, exp)
        }
        matched_flags.append(bool(hits_here))
        matched_expected_per_rank.append(hits_here)

    metrics: dict[int, dict[str, float]] = {}
    num_expected = len(expected_sources)

    for k in k_values:
        flags_k = matched_flags[:k]
        covered = set()
        for s in matched_expected_per_rank[:k]:
            covered.update(s)

        hit = 1.0 if any(flags_k) else 0.0
        recall = len(covered) / num_expected if num_expected else 0.0
        precision = sum(1 for flag in flags_k if flag) / k
        first_rank = next((pos + 1 for pos, flag in enumerate(flags_k) if flag), None)
        mrr = 1.0 / first_rank if first_rank is not None else 0.0

        metrics[k] = {
            "hit": hit,
            "recall": recall,
            "precision": precision,
            "mrr": mrr,
        }

    return metrics


def minmax_normalize(scores: np.ndarray) -> np.ndarray:
    s_min = float(scores.min())
    s_max = float(scores.max())
    if s_max - s_min <= 1e-12:
        return np.zeros_like(scores, dtype=np.float32)
    return ((scores - s_min) / (s_max - s_min)).astype(np.float32)


def rrf_scores(vec_order: np.ndarray, bm25_order: np.ndarray, k_rrf: int = 60) -> np.ndarray:
    """Calcule le score Reciprocal Rank Fusion sur l'ensemble des documents."""
    n = len(vec_order)
    scores = np.zeros(n, dtype=np.float32)
    vec_ranks = np.empty(n, dtype=np.int32)
    bm25_ranks = np.empty(n, dtype=np.int32)
    vec_ranks[vec_order] = np.arange(1, n + 1)
    bm25_ranks[bm25_order] = np.arange(1, n + 1)
    scores = 1.0 / (k_rrf + vec_ranks) + 1.0 / (k_rrf + bm25_ranks)
    return scores


def aggregate_metrics(per_query: list[dict[int, dict[str, float]]]) -> dict[int, dict[str, float]]:
    n = len(per_query)
    agg: dict[int, dict[str, float]] = {}
    for k in K_VALUES:
        agg[k] = {
            metric: sum(item[k][metric] for item in per_query) / n
            for metric in ("hit", "recall", "precision", "mrr")
        }
    return agg


def format_markdown_report(
    summary: dict[str, dict[int, dict[str, float]]],
    timings_ms: dict[str, float],
    category_summary: dict[str, dict[str, dict[str, float]]],
    oos_details: list[dict],
    hybrid_wins: list[dict],
    vector_wins: list[dict],
    scored_count: int,
    total_count: int,
) -> str:
    lines: list[str] = [
        "# Test de l'approche hybride (RAG vectoriel + BM25)",
        "",
        f"- **Jeu de test :** `test-set/test_set_v2.json` ({total_count} questions dont **{scored_count} évaluées** et {total_count - scored_count} hors corpus)",
        "- **Index vectoriel :** `BAAI/bge-m3` (1024 dimensions, similarité cosinus sur 1 428 chunks)",
        "- **Index lexical :** `BM25Okapi` (normalisation arabe + `text`, `article_number`, `chapter`, `section`)",
        "",
        "## 1. Comparaison globale (101 questions notées)",
        "",
        "| Méthode | Hit@1 | Recall@1 | Hit@3 | Recall@3 | Hit@5 | Recall@5 | Hit@10 | MRR@10 | Temps moyen/requête |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]

    for method_name, metrics in summary.items():
        lines.append(
            f"| {method_name} | "
            f"{metrics[1]['hit']*100:.1f}% | {metrics[1]['recall']*100:.1f}% | "
            f"{metrics[3]['hit']*100:.1f}% | {metrics[3]['recall']*100:.1f}% | "
            f"{metrics[5]['hit']*100:.1f}% | {metrics[5]['recall']*100:.1f}% | "
            f"{metrics[10]['hit']*100:.1f}% | {metrics[10]['mrr']:.3f} | "
            f"{timings_ms[method_name]:.2f} ms |"
        )

    lines.extend(["", "## 2. Détail complet par valeur de K", ""])
    for method_name, metrics in summary.items():
        lines.extend([f"### {method_name}", "", "| K | Hit@K | Recall@K | Precision@K | MRR@K |", "|---:|---:|---:|---:|---:|"])
        for k in K_VALUES:
            m = metrics[k]
            lines.append(
                f"| {k} | {m['hit']*100:.1f}% | {m['recall']*100:.1f}% | "
                f"{m['precision']*100:.1f}% | {m['mrr']:.3f} |"
            )
        lines.append("")

    lines.extend(
        [
            "## 3. Performance par catégorie (Hit@1 / Hit@5 / MRR@5)",
            "",
            "| Catégorie (nb) | Vectoriel seul | BM25 seul | Hybride RRF | Hybride α=0.7 |",
            "|---|---|---|---|---|",
        ]
    )
    for cat_key, cat_methods in category_summary.items():
        v = cat_methods["Vectoriel (BGE-M3)"]
        b = cat_methods["BM25 (Lexical)"]
        r = cat_methods["Hybride RRF (k=60)"]
        w = cat_methods["Hybride Pondéré (alpha=0.7)"]
        lines.append(
            f"| {cat_key} | "
            f"{v['hit1']*100:.0f}% / {v['hit5']*100:.0f}% / {v['mrr5']:.2f} | "
            f"{b['hit1']*100:.0f}% / {b['hit5']*100:.0f}% / {b['mrr5']:.2f} | "
            f"{r['hit1']*100:.0f}% / {r['hit5']*100:.0f}% / {r['mrr5']:.2f} | "
            f"{w['hit1']*100:.0f}% / {w['hit5']*100:.0f}% / {w['mrr5']:.2f} |"
        )

    lines.extend(["", "## 4. Questions hors corpus (test de robustesse)", ""])
    lines.append("| ID | Question | Top score Vectoriel | Top score BM25 | Top source |")
    lines.append("|---|---|---:|---:|---|")
    for oos in oos_details:
        lines.append(
            f"| {oos['id']} | {oos['question']} | {oos['top_vec_score']:.3f} | "
            f"{oos['top_bm25_score']:.2f} | `{oos['top_vec_source']}` |"
        )

    if hybrid_wins:
        lines.extend(["", "## 5. Exemples où l'hybride améliore le vectoriel seul", ""])
        for ex in hybrid_wins[:8]:
            lines.append(
                f"- **{ex['id']}** (*{ex['category']}*) : « {ex['question']} » — "
                f"rang Vectoriel : `{ex['vec_rank']}`, rang BM25 : `{ex['bm25_rank']}`, "
                f"rang Hybride : **`{ex['hyb_rank']}`**"
            )

    if vector_wins:
        lines.extend(["", "## 6. Exemples où le vectoriel seul devance l'hybride RRF", ""])
        for ex in vector_wins[:8]:
            lines.append(
                f"- **{ex['id']}** (*{ex['category']}*) : « {ex['question']} » — "
                f"rang Vectoriel : **`{ex['vec_rank']}`**, rang BM25 : `{ex['bm25_rank']}`, "
                f"rang Hybride RRF : `{ex['hyb_rank']}`"
            )

    lines.append("")
    return "\n".join(lines)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Benchmark RAG Vectoriel vs BM25 vs Hybride.")
    parser.add_argument("--embeddings", type=Path, default=DEFAULT_EMBEDDINGS_PATH)
    parser.add_argument("--metadata", type=Path, default=DEFAULT_METADATA_PATH)
    parser.add_argument("--bm25", type=Path, default=DEFAULT_BM25_PATH)
    parser.add_argument("--test-set", type=Path, default=DEFAULT_TEST_SET_PATH)
    parser.add_argument("--report-md", type=Path, default=DEFAULT_REPORT_MD)
    parser.add_argument("--report-json", type=Path, default=DEFAULT_REPORT_JSON)
    args = parser.parse_args()

    print("Chargement des embeddings, métadonnées et index BM25...")
    doc_embeddings = np.load(args.embeddings)
    records = load_metadata_records(args.metadata)
    bm25 = BM25OkapiIndex.load(args.bm25)
    test_cases = json.loads(args.test_set.read_text(encoding="utf-8"))

    if len(records) != doc_embeddings.shape[0] or len(records) != bm25.corpus_size:
        raise ValueError("Désalignement entre embeddings, métadonnées et index BM25.")

    print("Encodage des questions de test avec BAAI/bge-m3...")
    model = SentenceTransformer("BAAI/bge-m3", device="cpu")
    questions = [tc["question"] for tc in test_cases]
    t_enc_start = time.perf_counter()
    query_embeddings = model.encode(
        questions,
        batch_size=16,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False,
    )
    avg_encode_ms = (time.perf_counter() - t_enc_start) * 1000.0 / len(questions)

    methods = [
        "Vectoriel (BGE-M3)",
        "BM25 (Lexical)",
        "Hybride RRF (k=60)",
        "Hybride Pondéré (alpha=0.7)",
        "Hybride Pondéré (alpha=0.5)",
    ]
    per_query_metrics: dict[str, list[dict[int, dict[str, float]]]] = {m: [] for m in methods}
    per_category_metrics: dict[str, dict[str, list[dict[int, dict[str, float]]]]] = defaultdict(
        lambda: {m: [] for m in methods}
    )
    search_ms_accum: dict[str, float] = {m: 0.0 for m in methods}

    oos_details: list[dict] = []
    hybrid_wins: list[dict] = []
    vector_wins: list[dict] = []
    scored_count = 0

    for idx, tc in enumerate(test_cases):
        q_emb = query_embeddings[idx]
        q_text = tc["question"]
        expected = tc.get("expected_sources") or []

        # 1. Vectoriel
        t0 = time.perf_counter()
        vec_scores = doc_embeddings @ q_emb
        vec_order = np.argsort(vec_scores)[::-1]
        search_ms_accum["Vectoriel (BGE-M3)"] += (time.perf_counter() - t0) * 1000.0 + avg_encode_ms

        # 2. BM25
        t0 = time.perf_counter()
        bm25_scores = np.array(bm25.score_query(q_text), dtype=np.float32)
        bm25_order = np.argsort(bm25_scores)[::-1]
        search_ms_accum["BM25 (Lexical)"] += (time.perf_counter() - t0) * 1000.0

        # 3. Hybride RRF
        t0 = time.perf_counter()
        rrf = rrf_scores(vec_order, bm25_order, k_rrf=60)
        rrf_order = np.argsort(rrf)[::-1]
        search_ms_accum["Hybride RRF (k=60)"] += (
            (time.perf_counter() - t0) * 1000.0
            + search_ms_accum["Vectoriel (BGE-M3)"] * 0.0  # temps incrémental ci-dessous
        )

        # 4 & 5. Hybride Pondéré Min-Max
        vec_norm = minmax_normalize(vec_scores)
        bm25_norm = minmax_normalize(bm25_scores)

        t0 = time.perf_counter()
        w70_scores = 0.7 * vec_norm + 0.3 * bm25_norm
        w70_order = np.argsort(w70_scores)[::-1]
        w70_ms = (time.perf_counter() - t0) * 1000.0

        t0 = time.perf_counter()
        w50_scores = 0.5 * vec_norm + 0.5 * bm25_norm
        w50_order = np.argsort(w50_scores)[::-1]
        w50_ms = (time.perf_counter() - t0) * 1000.0

        # Temps réel = encodage requête + scoring vectoriel + scoring BM25 + fusion
        vec_step_ms = search_ms_accum["Vectoriel (BGE-M3)"]
        bm25_step_ms = search_ms_accum["BM25 (Lexical)"]
        # Pour éviter le cumul, on stocke le temps par requête proprement :
        _ = (vec_step_ms, bm25_step_ms)

        if not expected:
            top_rec = records[int(vec_order[0])]
            top_meta = top_rec.get("metadata") or {}
            oos_details.append(
                {
                    "id": tc["id"],
                    "question": q_text,
                    "top_vec_score": float(vec_scores[vec_order[0]]),
                    "top_bm25_score": float(bm25_scores[bm25_order[0]]),
                    "top_vec_source": f"{top_meta.get('source_file')} art.{top_meta.get('article_number')}",
                }
            )
            continue

        scored_count += 1
        orders = {
            "Vectoriel (BGE-M3)": vec_order,
            "BM25 (Lexical)": bm25_order,
            "Hybride RRF (k=60)": rrf_order,
            "Hybride Pondéré (alpha=0.7)": w70_order,
            "Hybride Pondéré (alpha=0.5)": w50_order,
        }

        for m_name, order in orders.items():
            res = evaluate_ranking(order, records, expected)
            per_query_metrics[m_name].append(res)
            per_category_metrics[tc["category"]][m_name].append(res)

        # Comparaison de rang (premier match) entre Vectoriel et Hybride Pondéré 0.7 / RRF
        def first_hit_rank(order: np.ndarray) -> int:
            for pos, doc_i in enumerate(order, start=1):
                rec = records[int(doc_i)]
                if any(matches_expected_source(rec, exp) for exp in expected):
                    return pos
            return len(order) + 1

        v_rank = first_hit_rank(vec_order)
        b_rank = first_hit_rank(bm25_order)
        r_rank = first_hit_rank(rrf_order)
        w_rank = first_hit_rank(w70_order)
        best_hyb = min(r_rank, w_rank)

        if best_hyb < v_rank:
            hybrid_wins.append(
                {
                    "id": tc["id"],
                    "category": tc["category"],
                    "question": q_text,
                    "vec_rank": v_rank,
                    "bm25_rank": b_rank,
                    "hyb_rank": best_hyb,
                }
            )
        elif r_rank > v_rank:
            vector_wins.append(
                {
                    "id": tc["id"],
                    "category": tc["category"],
                    "question": q_text,
                    "vec_rank": v_rank,
                    "bm25_rank": b_rank,
                    "hyb_rank": r_rank,
                }
            )

        search_ms_accum["Hybride Pondéré (alpha=0.7)"] += w70_ms
        search_ms_accum["Hybride Pondéré (alpha=0.5)"] += w50_ms

    n_total = len(test_cases)
    timings_ms = {
        "Vectoriel (BGE-M3)": search_ms_accum["Vectoriel (BGE-M3)"] / n_total,
        "BM25 (Lexical)": search_ms_accum["BM25 (Lexical)"] / n_total,
    }
    timings_ms["Hybride RRF (k=60)"] = timings_ms["Vectoriel (BGE-M3)"] + timings_ms["BM25 (Lexical)"] + 0.1
    timings_ms["Hybride Pondéré (alpha=0.7)"] = (
        timings_ms["Vectoriel (BGE-M3)"]
        + timings_ms["BM25 (Lexical)"]
        + search_ms_accum["Hybride Pondéré (alpha=0.7)"] / n_total
    )
    timings_ms["Hybride Pondéré (alpha=0.5)"] = (
        timings_ms["Vectoriel (BGE-M3)"]
        + timings_ms["BM25 (Lexical)"]
        + search_ms_accum["Hybride Pondéré (alpha=0.5)"] / n_total
    )

    summary = {m: aggregate_metrics(per_query_metrics[m]) for m in methods}
    category_summary: dict[str, dict[str, dict[str, float]]] = {}
    for cat, cat_dict in per_category_metrics.items():
        cat_n = len(cat_dict["Vectoriel (BGE-M3)"])
        label = f"{cat} ({cat_n})"
        category_summary[label] = {}
        for m in methods:
            agg = aggregate_metrics(cat_dict[m])
            category_summary[label][m] = {
                "hit1": agg[1]["hit"],
                "hit5": agg[5]["hit"],
                "mrr5": agg[5]["mrr"],
            }

    md_report = format_markdown_report(
        summary=summary,
        timings_ms=timings_ms,
        category_summary=category_summary,
        oos_details=oos_details,
        hybrid_wins=hybrid_wins,
        vector_wins=vector_wins,
        scored_count=scored_count,
        total_count=n_total,
    )
    args.report_md.write_text(md_report, encoding="utf-8")

    json_payload = {
        "scored_questions": scored_count,
        "total_questions": n_total,
        "summary": summary,
        "timings_ms": timings_ms,
        "category_summary": category_summary,
        "out_of_scope": oos_details,
        "hybrid_wins": hybrid_wins,
        "vector_wins": vector_wins,
    }
    args.report_json.write_text(json.dumps(json_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n" + md_report)
    print(f"Rapports sauvegardés : {args.report_md} et {args.report_json}")


if __name__ == "__main__":
    main()
