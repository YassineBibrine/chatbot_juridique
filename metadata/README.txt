Metadata extraction deliverables
==============================

Run:
  python metadata\build_metadata_catalog.py

This script creates new files only in the metadata/ folder.
It does not modify the PDFs, extracted texts, cleaning assignments,
cleaned corpus, or existing JSONL chunk files.

Generated files:
- documents.csv: document inventory in tabular form
- documents.jsonl: document inventory in JSONL form
- chunk_metadata_index.jsonl: searchable metadata index of existing chunks
- missing_chunk_metadata.csv: chunks missing essential metadata fields
- extraction_report.txt: counts and extraction summary
