"""Construction et sauvegarde sur disque de l'index lexical BM25 pour le corpus juridique.

Indexe les 1 428 chunks depuis `embeddings/chunks_metadata.jsonl` en incluant
le texte ainsi que les métadonnées juridiques utiles (`article_number`, `chapter`,
`section`, et le titre/nom de loi s'il est en arabe).
"""

from __future__ import annotations

import argparse
import json
import math
import pickle
import re
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_METADATA_PATH = Path("embeddings/chunks_metadata.jsonl")
DEFAULT_OUTPUT_DIR = Path("bm25_index")

ARABIC_DIACRITICS_RE = re.compile(r"[\u064B-\u065F\u0670\u0640]")
ARABIC_CHAR_RE = re.compile(r"[\u0621-\u064A]")
TOKEN_RE = re.compile(r"[\u0621-\u064A]+|[0-9]+(?:[./-][0-9]+)*|[a-zA-Z]+")

ARABIC_STOPWORDS = frozenset(
    {
        "في",
        "من",
        "على",
        "الى",
        "عن",
        "ان",
        "او",
        "و",
        "ف",
        "ب",
        "ل",
        "ك",
        "ما",
        "لا",
        "لم",
        "لن",
        "قد",
        "هل",
        "كيف",
        "متى",
        "كم",
        "اي",
        "ايه",
        "هذا",
        "هذه",
        "ذلك",
        "تلك",
        "الذي",
        "التي",
        "الذين",
        "اللواتي",
        "هو",
        "هي",
        "هم",
        "هن",
        "كان",
        "كانت",
        "يكون",
        "تكون",
        "بين",
        "بعد",
        "قبل",
        "عند",
        "مع",
        "كل",
        "بعض",
        "غير",
        "دون",
        "حسب",
        "وفق",
        "وفقا",
        "طبقا",
        "بموجب",
        "بشأن",
        "حول",
        "ضد",
        "نحو",
        "تجاه",
        "اعلاه",
        "ادناه",
        "المذكور",
        "المذكورة",
        "المشار",
        "اليها",
        "اليه",
        "منه",
        "منها",
        "عنه",
        "عنها",
        "فيه",
        "فيها",
        "عليه",
        "عليها",
        "له",
        "لها",
        "لهم",
        "بها",
        "به",
    }
)


def normalize_arabic(text: str) -> str:
    """Normalise le texte arabe pour réduire les variations orthographiques."""
    text = unicodedata.normalize("NFC", text)
    text = ARABIC_DIACRITICS_RE.sub("", text)
    text = (
        text.replace("أ", "ا")
        .replace("إ", "ا")
        .replace("آ", "ا")
        .replace("ٱ", "ا")
        .replace("ى", "ي")
    )
    return text.lower()


def tokenize_legal_text(text: str, expand_al_prefix: bool = True) -> list[str]:
    """Tokenise un texte juridique arabe en conservant les numéros d'articles et de lois."""
    normalized = normalize_arabic(text)
    raw_tokens = TOKEN_RE.findall(normalized)
    tokens: list[str] = []

    for tok in raw_tokens:
        if tok in ARABIC_STOPWORDS:
            continue
        if len(tok) == 1 and not tok.isdigit():
            continue
        tokens.append(tok)
        if expand_al_prefix and tok.startswith("ال") and len(tok) >= 5:
            stripped = tok[2:]
            if stripped not in ARABIC_STOPWORDS:
                tokens.append(stripped)

    return tokens


def build_indexed_document_text(record: dict) -> str:
    """Construit le texte complet indexé par BM25 (métadonnées juridiques + corps)."""
    meta = record.get("metadata") or {}
    parts: list[str] = []

    article = str(meta.get("article_number") or "").strip()
    if article:
        parts.append(f"المادة {article} الفصل {article}")

    for field in ("chapter", "section"):
        val = str(meta.get(field) or "").strip()
        if val:
            parts.append(val)

    law_name = str(meta.get("law_name") or "").strip()
    if law_name and ARABIC_CHAR_RE.search(law_name):
        parts.append(law_name)

    parts.append(record.get("text", ""))
    return " ".join(parts)


class BM25OkapiIndex:
    """Implémentation autonome de BM25Okapi persistable sur disque."""

    def __init__(
        self,
        tokenized_corpus: list[list[str]],
        k1: float = 1.5,
        b: float = 0.75,
        expand_al_prefix: bool = True,
    ) -> None:
        self.k1 = k1
        self.b = b
        self.expand_al_prefix = expand_al_prefix
        self.corpus_size = len(tokenized_corpus)
        self.doc_freqs: list[Counter[str]] = []
        self.doc_len: list[int] = []
        self.idf: dict[str, float] = {}

        df: Counter[str] = Counter()
        total_len = 0

        for doc_tokens in tokenized_corpus:
            freqs = Counter(doc_tokens)
            self.doc_freqs.append(freqs)
            d_len = len(doc_tokens)
            self.doc_len.append(d_len)
            total_len += d_len
            for term in freqs:
                df[term] += 1

        self.avgdl = total_len / self.corpus_size if self.corpus_size else 0.0
        for term, freq in df.items():
            # Formule standard BM25Okapi (Lucene/Robertson IDF positive lissée)
            self.idf[term] = math.log(1.0 + (self.corpus_size - freq + 0.5) / (freq + 0.5))

    def score_query(self, query: str) -> list[float]:
        """Calcule le score BM25 de chaque document pour une requête donnée."""
        q_tokens = tokenize_legal_text(query, expand_al_prefix=self.expand_al_prefix)
        scores = [0.0] * self.corpus_size
        if not q_tokens or self.avgdl == 0.0:
            return scores

        for doc_idx, freqs in enumerate(self.doc_freqs):
            d_len = self.doc_len[doc_idx]
            norm_len = 1.0 - self.b + self.b * (d_len / self.avgdl)
            score = 0.0
            for term in q_tokens:
                tf = freqs.get(term)
                if not tf:
                    continue
                idf = self.idf.get(term, 0.0)
                score += idf * (tf * (self.k1 + 1.0)) / (tf + self.k1 * norm_len)
            scores[doc_idx] = score

        return scores

    def save(self, path: Path) -> None:
        with path.open("wb") as fh:
            pickle.dump(self, fh, protocol=pickle.HIGHEST_PROTOCOL)

    @classmethod
    def load(cls, path: Path) -> "BM25OkapiIndex":
        with path.open("rb") as fh:
            obj = pickle.load(fh)
        if not isinstance(obj, cls):
            raise TypeError(f"Objet inattendu dans {path}")
        return obj


def load_metadata_records(metadata_path: Path) -> list[dict]:
    records: list[dict] = []
    with metadata_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            raw = line.strip()
            if raw:
                records.append(json.loads(raw))
    return records


def main() -> None:
    parser = argparse.ArgumentParser(description="Construit et sauvegarde l'index BM25 sur disque.")
    parser.add_argument("--metadata-path", type=Path, default=DEFAULT_METADATA_PATH)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--k1", type=float, default=1.5)
    parser.add_argument("--b", type=float, default=0.75)
    parser.add_argument("--no-al-expand", action="store_true")
    args = parser.parse_args()

    records = load_metadata_records(args.metadata_path)
    expand_al = not args.no_al_expand
    tokenized_corpus = [
        tokenize_legal_text(build_indexed_document_text(rec), expand_al_prefix=expand_al)
        for rec in records
    ]

    index = BM25OkapiIndex(
        tokenized_corpus=tokenized_corpus,
        k1=args.k1,
        b=args.b,
        expand_al_prefix=expand_al,
    )

    args.output_dir.mkdir(parents=True, exist_ok=True)
    pkl_path = args.output_dir / "bm25_index.pkl"
    manifest_path = args.output_dir / "bm25_manifest.json"

    index.save(pkl_path)
    manifest = {
        "algorithm": "BM25Okapi",
        "k1": args.k1,
        "b": args.b,
        "expand_al_prefix": expand_al,
        "indexed_fields": ["article_number (المادة/الفصل)", "chapter", "section", "law_name (si arabe)", "text"],
        "total_documents": index.corpus_size,
        "vocabulary_size": len(index.idf),
        "avg_doc_tokens": round(index.avgdl, 2),
        "source_metadata": str(args.metadata_path).replace("\\", "/"),
        "index_file": pkl_path.name,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    print(
        f"Index BM25 sauvegardé dans {pkl_path} | docs={index.corpus_size} "
        f"| vocab={len(index.idf)} | avg_tokens={index.avgdl:.1f}"
    )


if __name__ == "__main__":
    main()
