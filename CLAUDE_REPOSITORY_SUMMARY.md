# Repository Summary for Claude

## Purpose

This repository implements a Moroccan legal information chatbot based on retrieval-augmented generation (RAG). It is centered on Arabic legal questions and uses the repository's local corpus to retrieve relevant passages before asking an Ollama language model to answer.

The primary domain is Moroccan labor law and social security law, with additional laws and decrees in the corpus.

## Important repository instructions

- The chatbot must answer legal questions in Arabic.
- It should answer only from the retrieved passages, not from ungrounded general knowledge.
- Citations should use source labels such as `[1]`, `[2]`, and so on.
- Golden-dataset drafts under `test_data/test_set_ikram.json` and `test_data/test_set_hajar.json` must not be indexed or inserted into prompts.
- Python scripts should remain under `scripts/` and should resolve repository-relative paths from the repository root.
- This project does not yet provide a web application or API server; the current interface is command-line Python.

## High-level architecture

```text
PDF sources
  -> text extraction
  -> cleaning and chunking
  -> 1428 JSONL chunks
  -> BGE-M3 embeddings
  -> ChromaDB vector index
  -> optional BM25 lexical index
  -> hybrid/vector retrieval
  -> retrieved context
  -> Ollama chat model
  -> Arabic answer with citations
```

## Main entry points

- `scripts/simple_chat.py`: interactive-style, one-question RAG CLI. It loads `.env`, retrieves passages from ChromaDB, calls Ollama's `/api/chat`, and prints the answer plus source references.
- `scripts/retriever.py`: reusable retrieval layer supporting ChromaDB and FAISS. It embeds queries with `BAAI/bge-m3`, preprocesses them, retrieves top-K chunks, and builds readable source references.
- `scripts/evaluate.py`: evaluates vector retrieval against a JSON test set using Hit@K, Recall@K, Precision@K, and MRR.
- `test_hybrid_rag.py`: compares vector retrieval, BM25, reciprocal-rank fusion, and weighted hybrid retrieval.
- `scripts/build_chromadb.py`: loads precomputed embeddings and metadata into persistent ChromaDB.
- `build_bm25_index.py`: creates and persists the standalone Arabic-aware BM25 index.
- `scripts/extract_pdfs.py`: extracts PDF text with page markers.
- `scripts/chunk_cleaned_corpus.py`: splits cleaned legal text into article-level, traceable JSONL chunks.
- `scripts/build_metadata_catalog.py`: generates document and chunk metadata reports.
- `scripts/clean_text.py`: conservative whitespace and Unicode cleanup with OCR review reporting.

## Repository layout

- `pdfs/`: original PDF documents, divided into `data/` and `official_gazette/`.
- `extracted_text/`: extracted and cleaned text, including OCR-review and assignment material.
- `chunks/`: 1428 article-level chunk records across six JSONL files.
- `embeddings/`: precomputed BGE-M3 embeddings and aligned chunk metadata.
- `vector_store/chroma_db/`: persistent ChromaDB vector index.
- `bm25_index.pkl` and `bm25_manifest.json`: persisted BM25 index and its metadata.
- `metadata/`: document inventory, consolidated metadata, chunk metadata index, and extraction/missing-field reports.
- `test_data/`: the latest/test-set files used for hybrid evaluation.
- `Retrieval_et_Tests/`: earlier retrieval test set and reports.
- `markdown/`: legacy or report-oriented Markdown documentation.

## Indexed corpus

The metadata manifest reports:

- 14 source documents discovered
- 1428 indexed chunks
- Embedding model: `BAAI/bge-m3`
- Embedding dimension: 1024
- Embedding type: normalized `float32`
- Vector metric: cosine similarity
- Chroma collection: `code_travail_bge_m3`

Chunk distribution:

| Source JSONL | Chunks |
|---|---:|
| `member_1_structured.chunks.jsonl` | 295 |
| `member_2_clean.chunks.jsonl` | 284 |
| `member_3.chunks.jsonl` | 369 |
| `member_4_sample.jsonl` | 280 |
| `member_5.chunks.jsonl` | 151 |
| `membre_6.chunks.jsonl` | 49 |

The corpus includes Moroccan labor law, social security, worker-domestic work, employment training, the strike law, minimum wage decrees, and official gazette material. The exact legal scope should be verified in `metadata/documents.csv` and `metadata/all_metadata.json`.

## Retrieval behavior

The `Retriever` class:

1. Normalizes the query using Unicode NFC and whitespace cleanup.
2. Optionally lowercases or removes accents.
3. Embeds the query with `BAAI/bge-m3`.
4. Queries ChromaDB using cosine similarity or uses the optional FAISS backend.
5. Builds a source reference from document title/law name, chapter, article, source file, and page range.
6. Formats the top-K passages for the generation prompt.

The system prompt requires a short Arabic answer of one to three sentences, forbids unsupported general knowledge, distinguishes separate legal conditions, and asks for citations. It explicitly directs the model to say that evidence is insufficient instead of guessing.

The default chat configuration uses:

- Ollama base URL: `http://localhost:11434`
- Model: `qwen3.5:4b`
- Timeout: 300 seconds
- Maximum generated tokens: 256
- Retrieval top-K: 5

Local Ollama requires no API key. Ollama Cloud requires `OLLAMA_API_KEY`.

## Evaluation status

The most recent hybrid evaluation in `hybrid_test_results.md` covers 104 questions: 101 in-corpus questions and 3 out-of-corpus questions.

Main result table:

| Method | Hit@1 | Hit@5 | Hit@10 | MRR@10 |
|---|---:|---:|---:|---:|
| Vector (BGE-M3) | 78.2% | 96.0% | 97.0% | 0.868 |
| BM25 | 66.3% | 87.1% | 92.1% | 0.758 |
| Hybrid RRF | 71.3% | 91.1% | 95.0% | 0.802 |
| Weighted hybrid (alpha=0.7) | 76.2% | 96.0% | 99.0% | 0.852 |

The vector retriever currently performs better than simple hybrid RRF on this test set, but a weighted hybrid strongly favors the vector side and performs close to the vector-only approach. An earlier 26/29-question vector report reported Hit@1 of 88% and Hit@3/Recall@3 of 100%.

The tests identify several weaknesses:

- Neighboring articles can be confused.
- Symmetric articles with opposite parties or obligations can be misranked.
- BM25 performs poorly for some natural-language questions.
- Cross-law and cross-subject retrieval can introduce irrelevant passages.
- Out-of-corpus detection is not reliable with retrieval scores alone.
- The test sets are relatively small and do not cover dialect, typos, or many real-user phrasings.

## Known data and implementation issues

- Some `law_name` values are filenames or dates instead of real legal titles.
- `member_1_structured.txt` may contain several different laws under a shared metadata value.
- Article identifiers are duplicated across files and laws.
- Article numbering contains Arabic-word and repeated-article variants.
- `page_range` is missing for many chunks or may represent a whole document rather than the exact page.
- Golden datasets are drafts and must remain isolated from indexing and prompts.
- The metadata reports indicate no missing required metadata fields, but the report itself documents correctness problems in some fields.
- The code has no formal dependency manifest or lockfile in the repository; dependencies must be installed or inferred from imports.
- The BM25 and hybrid scripts use a stale path reference to `test-set/test_set_v2.json` in some docstrings/defaults, while the actual test set is under `test_data/test_set_v2.json`.

## Configuration

Copy `.env.example` to `.env` and configure as needed:

```dotenv
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen3.5:4b
OLLAMA_API_KEY=
OLLAMA_TIMEOUT=300
OLLAMA_MAX_TOKENS=256
RETRIEVAL_TOP_K=5
```

Do not upload `.env`; it is excluded by `.gitignore`, and `.env.example` contains no secrets.

## Typical commands

Run from the repository root:

```powershell
python scripts/extract_pdfs.py
python scripts/build_metadata_catalog.py
python scripts/build_chromadb.py
python build_bm25_index.py
python scripts/simple_chat.py --question "ما هي مدة الشغل العادية في الأسبوع؟"
python scripts/evaluate.py --test-set test_data/test_set_v2.json
python test_hybrid_rag.py
```

The actual scripts may accept additional arguments. Use `--help` for the authoritative CLI options.

For the chat CLI, ensure Ollama is running and that the configured model is available:

```powershell
python scripts/simple_chat.py --question "ما هي مدة الفصل لسبب مشروع؟" --top-k 5
```

## Suggested improvements

- Improve law-name, article-number, and page metadata quality.
- Add metadata filters for specific laws when names are explicitly present in a question.
- Retrieve and include cross-referenced articles.
- Add a multilingual reranker to reduce neighboring-article confusion.
- Distinguish out-of-corpus questions with a calibrated confidence policy.
- Expand tests to dialect, typo, vagueness, French/Arabic mixing, and multiple-law questions.
- Evaluate final answer quality, not only retrieval.
- Add an explicit dependency manifest and repeatable setup instructions.
- Add automated tests around retrieval, chunk metadata, source formatting, and chat response validation.

## File-change guidance

When changing this repository:

- Preserve the project-relative path convention; scripts must work regardless of the caller's shell directory.
- Keep legal text and answer generation in Arabic.
- Do not modify or index golden-dataset drafts by default.
- Preserve source metadata and article traceability.
- Validate retrieval changes against `test_data/test_set_v2.json` and keep reports reproducible.
- Avoid guessing or correcting OCR/Arabic legal wording without explicit review.
- Keep generated indexes and reports documented because several artifacts are stored directly in the repository.
