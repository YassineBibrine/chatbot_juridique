import argparse
import csv
import json
import re
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PAGE_MARKER = re.compile(r"^===== Page (\d+) =====\s*$", re.MULTILINE)
ARABIC = re.compile(r"[ء-ي]")


def count_marked_pages(text_file: Path) -> int:
    if not text_file.is_file():
        return 0
    text = text_file.read_text(encoding="utf-8-sig")
    numbers = [int(value) for value in PAGE_MARKER.findall(text)]
    return max(numbers) if numbers else 0


def detect_language(text_file: Path) -> str:
    if not text_file.is_file():
        return "unknown"
    text = text_file.read_text(encoding="utf-8-sig")
    arabic_count = len(ARABIC.findall(text))
    latin_count = sum(char.isascii() and char.isalpha() for char in text)
    if arabic_count > latin_count:
        return "ar"
    if latin_count > arabic_count:
        return "fr"
    return "unknown"


def relative_path(path: Path, root: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


def inventory_documents(root: Path) -> list[dict]:
    records = []
    known_titles = {
        "02.24_3-3-2025": "ظهير شريف بتنفيذ القانون رقم 02.24 المتعلق بنظام الضمان الاجتماعي",
        "09.08_18-2-2009": "قانون حماية الأشخاص الذاتيين تجاه معالجة المعطيات ذات الطابع الشخصي",
        "18.12_3-3-2025": "قانون حوادث الشغل والأمراض المهنية",
        "19.12_10-8-2016": "تحديد شروط الشغل والتشغيل المتعلقة بالعاملات والعمال المنزليين",
        "51.99_5-6-2000": "القانون القاضي بإنشاء الوكالة الوطنية لإنعاش التشغيل والكفاءات",
        "60.17_5-10-2018": "قانون التكوين المستمر لفائدة أجراء القطاع الخاص",
        "65.00_29-1-2026": "قانون التأمين الإجباري الأساسي عن المرض",
        "65.99_16-7-2026": "مدونة الشغل",
        "99.15_29-2-2024": "قانون بإحداث نظام للمعاشات لفائدة فئات المهنيين والعمال المستقلين",
        "Loi-n°27.23_05-03-2025": "قانون رقم 27.23",
        "القانون رقم 97.15_21-10-2024 – حق الإضراب": "القانون رقم 97.15 المتعلق بحالة الإضراب",
        "المرسوم 2.25.983 – تحديد الحد الأدنى القانوني للأجر SMIG وSMAG لسنة 2026": "مرسوم رقم 2.25.983 بتحديد الحد الأدنى القانوني للأجر",
        "مرسوم رقم 2.08.702 بتحديد شكليات توجيه التنبيهات والملاحظات إلى المشغل-": "مرسوم رقم 2.08.702 بتحديد شكليات توجيه التنبيهات والملاحظات إلى المشغل",
        "12-11-2026 الجريدة الرسمية": "الجريدة الرسمية",
    }
    folders = (
        ("pdfs/data", "extracted_text/data"),
        ("pdfs/official_gazette", "extracted_text/official_gazette"),
    )

    for pdf_folder_name, text_folder_name in folders:
        pdf_folder = root / pdf_folder_name
        text_folder = root / text_folder_name
        for pdf_path in sorted(pdf_folder.glob("*.pdf")):
            stem = pdf_path.stem
            if pdf_folder_name == "pdfs/data" and stem == "02.24_3-3-2025":
                text_name = "02.24_3-3-2025_clean.txt"
            else:
                text_name = f"{stem}.txt"
            text_path = text_folder / text_name

            records.append(
                {
                    "document_id": stem,
                    "title": known_titles.get(stem, stem),
                    "law_number": "",
                    "royal_decree_number": "",
                    "document_type": "",
                    "publication_date": "",
                    "official_gazette_number": "",
                    "official_gazette_pages": "",
                    "source_pdf": relative_path(pdf_path, root),
                    "extracted_text": (
                        relative_path(text_path, root) if text_path.is_file() else ""
                    ),
                    "language": detect_language(text_path),
                    "extracted_page_count": count_marked_pages(text_path),
                    "extraction_status": "extracted" if text_path.is_file() else "missing",
                    "notes": "",
                }
            )
    return records


def write_documents_csv(output_path: Path, records: list[dict]) -> None:
    fields = (
        "document_id",
        "title",
        "law_number",
        "royal_decree_number",
        "document_type",
        "publication_date",
        "official_gazette_number",
        "official_gazette_pages",
        "source_pdf",
        "extracted_text",
        "language",
        "extracted_page_count",
        "extraction_status",
        "notes",
    )
    with output_path.open("w", encoding="utf-8-sig", newline="") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)


def write_chunk_index(root: Path, output_path: Path) -> dict:
    chunks_folder = root / "chunks"
    metadata_fields = (
        "source_file",
        "source_reference",
        "document_title",
        "law_name",
        "article_number",
        "chapter",
        "section",
        "language",
        "page_range",
    )
    required_fields = (
        "source_file",
        "source_reference",
        "document_title",
        "law_name",
        "language",
    )
    missing_records = []
    chunk_records = []
    chunk_count = 0

    with output_path.open("w", encoding="utf-8", newline="\n") as output_file:
        for jsonl_path in sorted(chunks_folder.glob("*.jsonl")):
            for line_number, line in enumerate(
                jsonl_path.read_text(encoding="utf-8-sig").splitlines(), start=1
            ):
                if not line.strip():
                    continue
                chunk = json.loads(line)
                chunk_count += 1
                metadata = chunk.get("metadata") or {}
                index_record = {
                    "source_chunk_file": relative_path(jsonl_path, root),
                    "source_line": line_number,
                    "chunk_id": chunk.get("chunk_id"),
                    "chunk_index": chunk.get("chunk_index"),
                    "part_index": chunk.get("part_index"),
                    "text_length": len(chunk.get("text") or ""),
                    **{field: metadata.get(field) for field in metadata_fields},
                }
                chunk_records.append(index_record)
                output_file.write(
                    json.dumps(index_record, ensure_ascii=False) + "\n"
                )

                missing = [
                    field
                    for field in required_fields
                    if metadata.get(field) in (None, "")
                ]
                if missing:
                    missing_records.append(
                        {
                            "source_chunk_file": index_record["source_chunk_file"],
                            "source_line": line_number,
                            "chunk_id": index_record["chunk_id"],
                            "missing_fields": ";".join(missing),
                        }
                    )

    return {
        "chunk_count": chunk_count,
        "missing_records": missing_records,
        "chunk_records": chunk_records,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create metadata reports without modifying existing project files."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=PROJECT_ROOT,
    )
    args = parser.parse_args()
    root = args.root.resolve()
    output_dir = root / "metadata"
    output_dir.mkdir(parents=True, exist_ok=True)

    records = inventory_documents(root)
    documents_csv = output_dir / "documents.csv"
    write_documents_csv(documents_csv, records)

    chunk_index = output_dir / "chunk_metadata_index.jsonl"
    chunk_report = write_chunk_index(root, chunk_index)
    missing_csv = output_dir / "missing_chunk_metadata.csv"
    with missing_csv.open("w", encoding="utf-8-sig", newline="") as output_file:
        writer = csv.DictWriter(
            output_file,
            fieldnames=("source_chunk_file", "source_line", "chunk_id", "missing_fields"),
        )
        writer.writeheader()
        writer.writerows(chunk_report["missing_records"])

    report = output_dir / "extraction_report.txt"
    report.write_text(
        "\n".join(
            (
                "Metadata extraction report",
                f"Documents discovered: {len(records)}",
                f"Documents with extracted text: {sum(r['extraction_status'] == 'extracted' for r in records)}",
                f"Documents missing extracted text: {sum(r['extraction_status'] == 'missing' for r in records)}",
                f"Chunks indexed: {chunk_report['chunk_count']}",
                f"Chunks with missing metadata fields: {len(chunk_report['missing_records'])}",
            )
        )
        + "\n",
        encoding="utf-8",
    )

    consolidated_metadata = output_dir / "all_metadata.json"
    consolidated_metadata.write_text(
        json.dumps(
            {
                "summary": {
                    "document_count": len(records),
                    "chunk_count": chunk_report["chunk_count"],
                    "chunks_with_missing_required_metadata": len(
                        chunk_report["missing_records"]
                    ),
                },
                "documents": records,
                "chunks": chunk_report["chunk_records"],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    print(f"Document catalog: {documents_csv}")
    print(f"Chunk metadata index: {chunk_index}")
    print(f"Consolidated metadata: {consolidated_metadata}")
    print(f"Missing metadata report: {missing_csv}")
    print(f"Extraction report: {report}")


if __name__ == "__main__":
    main()
