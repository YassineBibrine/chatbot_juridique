Metadata catalogue
==================

Run:
  python metadata\build_metadata_catalog.py

The script reads the PDFs, extracted text and existing chunk JSONL files.
It writes or refreshes the catalogue and reports in this folder only; it does
not modify the source PDFs, extracted texts, cleaned corpus or chunk files.

Generated files:
- all_metadata.json: complete metadata for all documents and all chunks
- documents.csv: document inventory in spreadsheet-friendly form
- chunk_metadata_index.jsonl: metadata index of all chunks
- missing_chunk_metadata.csv: chunks missing essential metadata fields
- extraction_report.txt: counts and extraction summary

Use all_metadata.json as the single consolidated file. The CSV and JSONL
files are optional convenience exports and can be regenerated with the script.
