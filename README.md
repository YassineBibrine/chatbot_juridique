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