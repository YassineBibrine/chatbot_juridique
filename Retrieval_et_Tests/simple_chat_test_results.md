# Simple Chat Test Results

**Date:** 2026-12-23  
**Status:** Operational for manual testing; not ready for unattended legal answers.

## Test configuration

- Chat model: local Ollama `qwen3.5:4b`
- Embedding model: `BAAI/bge-m3`
- Vector store: ChromaDB 1.5.9, collection `code_travail_bge_m3`
- Retrieval: dense vector similarity only; no BM25/hybrid search
- Required answer language: Modern Standard Arabic
- Live QA tests: `top_k=1`, plus one default `top_k=5` test
- Generation: native Ollama `/api/chat`, thinking disabled, maximum 256 generated tokens
- API key: not required for the local Ollama server
- Golden-set contents were used only for retrieval evaluation; they were not sent as LLM context.

## Retrieval benchmark

Ran the existing evaluator on `test_data/test_set_v2.json` with K values 1, 3, 5, and 10. Of 104 questions, 101 had expected sources and were scored; three out-of-scope questions were excluded from the metrics.

| K | Hit@K | Recall@K | Precision@K | MRR |
|---:|---:|---:|---:|---:|
| 1 | 77.2% | 72.6% | 77.2% | 0.772 |
| 3 | 95.0% | 93.6% | 34.7% | 0.856 |
| 5 | 95.0% | 94.1% | 21.0% | 0.856 |
| 10 | 96.0% | 96.0% | 10.8% | 0.858 |

The three benchmark out-of-scope queries still received top similarity scores from 0.509 to 0.539. This suggests retrieval alone does not reliably identify unsupported questions.

## Live generation checks

| Question | Retrieved source | Result |
|---|---|---|
| « ما هي مدة الشغل العادية في الأسبوع في النشاطات غير الفلاحية؟ » | Article 184, rank 1, score 0.738 | **Partial.** At `top_k=1`, the answer correctly gave 44 hours/week and 2,288 hours/year. At default `top_k=5`, it added a misleading statement that daily hours may exceed eight if distributed during the week, citing Article 349; that article concerns overtime, not a general permission. |
| « كم مرة يجب أن تؤدى أجور العمال والمستخدمين في الشهر؟ » | Article 363, rank 1, score 0.720 | **Pass.** Answer correctly distinguished workers (at least twice monthly, no more than 16 days apart) from employees (at least once monthly). |
| « ما أجل أداء أجر الأجير الذي يتقاضى أجره بالساعة إذا غادر الشغل من تلقاء نفسه؟ » | Article 365, rank 1, score 0.757 | **Fail.** The answer assigned 24 hours to voluntary departure and 72 hours to a different condition. Article 365 specifies 24 hours after dismissal and 72 hours after voluntary departure. A second question using the article's exact wording still assigned 24 hours to voluntary departure and gave 70 instead of 72 hours. |
| « ما حالة الطقس اليوم في الدار البيضاء؟ » (out of scope) | Unrelated Article 218, score 0.364 | **Pass for abstention.** Answer said the legal extracts contain no weather information. |

## Source PDF verification: Article 365

Compared the retrieved chunk with printed page 109 of the [source PDF](../pdfs/data/65.99_16-7-2026.pdf). The original Arabic text says the hourly/daily-paid worker is paid within 24 hours after dismissal, and within 72 hours after leaving work if they left the employer voluntarily. The cleaned corpus and the actual Chroma result preserve that same wording and condition order. The model's deadline mix-up is therefore a generation error, not an extraction error.

## Issues found and changes made during testing

- The first request through the OpenAI-compatible Ollama endpoint timed out at 120 seconds. A capped response on that endpoint returned reasoning tokens but no answer.
- Switched the script to Ollama's native chat endpoint with thinking disabled, a 256-token output cap, and a 300-second timeout. Live requests then returned answers.
- Fixed Windows console output so Arabic source citations print without an encoding failure.
- Set the system prompt to always answer in Modern Standard Arabic and tightened instructions to preserve conditions and associated deadlines.
- Earlier French-language probes were preliminary and are not counted as Arabic-perimeter acceptance tests.

## Conclusion

The local retrieval-to-generation path works and answers in Arabic, and retrieval coverage is strong by K=3. However, generation can misassign legal deadlines even when the correct article is retrieved, and the default top-5 context introduced an unrelated, misleading statement. Keep human review mandatory; consider validating numbers and conditions against cited passages and evaluating more number-sensitive Arabic cases before broader use. K=3 is worth testing as a default: it matched K=5 on Hit@K while returning fewer passages.
