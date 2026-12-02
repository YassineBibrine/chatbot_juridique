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
