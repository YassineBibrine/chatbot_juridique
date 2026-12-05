# chatbot_juridique

## Extracting PDF text

Install PyMuPDF with `python -m pip install pymupdf`, then run:

```powershell
python extract_pdfs.py
```

The script reads PDFs from `Data PDF` and `update files`, writing UTF-8 text
files with page markers to `extracted_text` and `jarida_extracted`,
respectively. It applies basic whitespace cleanup; the 02.24 document also
gets paragraph formatting cleanup. This does not correct OCR or Arabic reading
order, so verify extracted legal text against its source PDF.

## Safely cleaning extracted text

Run the cleaner on an extracted text file to create a separate cleaned copy and
a CSV of lines that may need manual review:

```powershell
python clean_text.py "jarida_extracted\cleaning_assignments_all\member_4.txt"
```

By default, this creates `member_4.cleaned.txt` and `member_4.review.csv`
beside the input file. The cleaner normalizes Unicode and spacing while
preserving line breaks, page markers, and legal wording. It does not repair
OCR errors; use the CSV to review lines with possible OCR artifacts against
the source PDF. Custom paths can be supplied with `--output` and `--report`.

## Cleaning a page-assigned document against its source extracts

For assignments containing `--- Source: ... | Pages ... ---` headers, rebuild
the page text directly from the referenced extracted source files and create
a page-by-page comparison report:

```powershell
python clean_assignment_from_sources.py "jarida_extracted\cleaning_assignments_all\member_4.txt"
```

By default this writes three files beside the assignment:
`member_4.cleaned.txt`, `member_4.source_comparison.csv`, and
`member_4.review.csv`. The script preserves the assignment instructions and
source headers, uses the referenced source-extracted text for each page, and
applies only the whitespace/Unicode cleanup from `clean_text.py`. It does not
guess legal corrections. The comparison CSV records exact and whitespace-
folded page matches; the review CSV lists lines with likely OCR artifacts.
Source extracts can still contain PDF/OCR errors, so verify uncertain legal
text against the PDF itself.

## Chunking cleaned legal documents

Chunk a single cleaned text file into article-level JSONL records:

```powershell
python chunk_cleaned_corpus.py "jarida_extracted\cleaned_text\cleaned_corpus\member_4.cleaned.txt" --output "chunks\member_4_sample.jsonl"
```

The script preserves article numbers, source references, detected headings,
language, and available page ranges. Structural Markdown headings are stored
as metadata rather than included in article text, and tracks each `Source`
block independently when an input contains multiple documents, including
Markdown-formatted `Source` headers. Only article content is chunked;
unattached footnotes and index material are not included.
OCR page labels such as `SOURCE : page53_corrigee.txt` and their equals-sign
separators are omitted from chunk text.
Titles and unattached introductions for new legal instruments end the preceding
article rather than being included in its text. Formal publication and
signature lines are omitted, while operative article wording is preserved.
Repealed-only provisions are retained as status chunks. It can split unusually
long articles with configurable overlap. Adjust `--max-chars` and
`--overlap-chars` if needed. Use `--exclude-repealed` to omit repeal-marker-only
records from a specific output.

## Metadata extraction deliverables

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

