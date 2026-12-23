"""Extract text from the corpus PDFs, preserving page boundaries.

Requires PyMuPDF: python -m pip install pymupdf
Run from the repository root with: python scripts/extract_pdfs.py
"""

import argparse
import re
import unicodedata
from pathlib import Path

import fitz


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_OUTPUT_DIRS = (
    ("pdfs/data", "extracted_text/data"),
    ("pdfs/official_gazette", "extracted_text/official_gazette"),
)
CLEAN_FILENAME = "02.24_3-3-2025.pdf"


def normalize_page_text(text: str) -> str:
    text = unicodedata.normalize("NFC", text).replace("\u0640", "")
    text = "".join(
        char
        for char in text
        if char in "\n\t" or unicodedata.category(char)[0] != "C"
    )
    lines = [
        re.sub(r"[ \t\u00a0]+", " ", line).strip()
        for line in text.splitlines()
    ]
    return "\n".join(lines).strip()


def clean_paragraph_text(text: str) -> str:
    paragraphs = []
    for paragraph in re.split(r"\n\s*\n+", text.strip()):
        lines = [
            re.sub(r"[ \t\u00a0]+", " ", line).strip()
            for line in paragraph.splitlines()
        ]
        paragraph_text = " ".join(line for line in lines if line)
        paragraph_text = re.sub(r"^-\s*\d+\s*-\s*", "", paragraph_text)
        if paragraph_text:
            paragraphs.append(paragraph_text)
    return "\n\n".join(paragraphs)


def extract_pdf(pdf_path: Path, output_path: Path, clean_paragraphs: bool) -> None:
    pages = []
    with fitz.open(pdf_path) as document:
        for page_number, page in enumerate(document, start=1):
            text = normalize_page_text(page.get_text("text"))
            if clean_paragraphs:
                text = clean_paragraph_text(text)
            pages.append(f"===== Page {page_number} =====\n{text}")

        page_count = len(document)

    output_path.write_text("\n\n".join(pages) + "\n", encoding="utf-8")
    print(f"{pdf_path.name}: {page_count} pages -> {output_path}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extract text from PDFs in the pdfs data folders."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=PROJECT_ROOT,
        help="Project root containing the PDF folders (defaults to the project root).",
    )
    args = parser.parse_args()
    root = args.root.resolve()

    for source_name, output_name in SOURCE_OUTPUT_DIRS:
        source_dir = root / source_name
        output_dir = root / output_name
        if not source_dir.is_dir():
            raise FileNotFoundError(f"PDF source folder not found: {source_dir}")

        pdf_paths = sorted(source_dir.glob("*.pdf"))
        if not pdf_paths:
            print(f"No PDFs found in {source_dir}")
            continue

        output_dir.mkdir(parents=True, exist_ok=True)
        for pdf_path in pdf_paths:
            if source_name == "pdfs/data" and pdf_path.name == CLEAN_FILENAME:
                output_name_for_pdf = f"{pdf_path.stem}_clean.txt"
                clean_paragraphs = True
            else:
                output_name_for_pdf = f"{pdf_path.stem}.txt"
                clean_paragraphs = False

            extract_pdf(
                pdf_path,
                output_dir / output_name_for_pdf,
                clean_paragraphs=clean_paragraphs,
            )


if __name__ == "__main__":
    main()
