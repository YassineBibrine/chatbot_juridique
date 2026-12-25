"""Create a source inventory and a conservative normalized metadata snapshot."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = Path("metadata/knowledge_graph")
PAGE_MARKER = re.compile(r"^===== Page (\d+) =====\s*$", re.MULTILINE)
LAW_NUMBER = re.compile(r"(?<!\d)(\d{1,3}\.\d{1,3}(?:\.\d{1,4})?)(?![\d.])")
WHITESPACE = re.compile(r"\s+")
PAGE_SOURCE_MARKER = re.compile(
    r"^\s*SOURCE\s*:\s*page(\d+)_corrigee\.txt\s*$", re.IGNORECASE
)
ARABIC_DIGITS = str.maketrans(
    "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
    "01234567890123456789",
)

CORPUS_SOURCE_SEGMENTS = {
    "member_1_structured.txt": [
        {
            "anchor": None,
            "source_pdf_stem": "02.24_3-3-2025",
            "legal_instrument_id_candidate": "LI_CAND_1_72_184",
            "legal_number_candidate": "1.72.184",
            "instrument_title_candidate": (
                "ظهير شريف بمثابة قانون رقم 1.72.184 يتعلق بنظام الضمان الاجتماعي"
            ),
            "legal_type_candidate": "dahir_or_enacting_instrument",
            "source_document_page_scope_candidate": "1-44",
            "provision_type_candidate": "chapter",
        },
        {
            "anchor": "09.08",
            "source_pdf_stem": "09.08_18-2-2009",
            "legal_instrument_id_candidate": "LI_CAND_09_08",
            "legal_number_candidate": "09.08",
            "instrument_title_candidate": (
                "قانون حماية الأشخاص الذاتيين تجاه معالجة المعطيات ذات الطابع الشخصي"
            ),
            "legal_type_candidate": "law",
            "source_document_page_scope_candidate": "1-32",
            "provision_type_candidate": "article",
        },
        {
            "anchor": "18.12",
            "source_pdf_stem": "18.12_3-3-2025",
            "legal_instrument_id_candidate": "LI_CAND_18_12",
            "legal_number_candidate": "18.12",
            "instrument_title_candidate": "قانون حوادث الشغل والأمراض المهنية",
            "legal_type_candidate": "law",
            "source_document_page_scope_candidate": "1-32",
            "provision_type_candidate": "article",
        },
    ],
    "member_2_clean.txt": [
        {
            "anchor": None,
            "source_pdf_stem": "18.12_3-3-2025",
            "legal_instrument_id_candidate": "LI_CAND_18_12",
            "legal_number_candidate": "18.12",
            "instrument_title_candidate": "قانون حوادث الشغل والأمراض المهنية",
            "legal_type_candidate": "law",
            "source_document_page_scope_candidate": "33-52",
            "provision_type_candidate": "article",
        },
        {
            "anchor": "19.12",
            "source_pdf_stem": "19.12_10-8-2016",
            "legal_instrument_id_candidate": "LI_CAND_19_12",
            "legal_number_candidate": "19.12",
            "instrument_title_candidate": (
                "تحديد شروط الشغل والتشغيل المتعلقة بالعاملات والعمال المنزليين"
            ),
            "legal_type_candidate": "law",
            "source_document_page_scope_candidate": "1-10",
            "provision_type_candidate": "article",
        },
        {
            "anchor": "51.99",
            "source_pdf_stem": "51.99_5-6-2000",
            "legal_instrument_id_candidate": "LI_CAND_51_99",
            "legal_number_candidate": "51.99",
            "instrument_title_candidate": (
                "القانون القاضي بإنشاء الوكالة الوطنية لإنعاش التشغيل والكفاءات"
            ),
            "legal_type_candidate": "law",
            "source_document_page_scope_candidate": "1-8",
            "provision_type_candidate": "article",
        },
        {
            "anchor": "60.17",
            "source_pdf_stem": "60.17_5-10-2018",
            "legal_instrument_id_candidate": "LI_CAND_60_17",
            "legal_number_candidate": "60.17",
            "instrument_title_candidate": "قانون التكوين المستمر لفائدة أجراء القطاع الخاص",
            "legal_type_candidate": "law",
            "source_document_page_scope_candidate": "1-13",
            "provision_type_candidate": "article",
        },
        {
            "anchor": "65.00",
            "source_pdf_stem": "65.00_29-1-2026",
            "legal_instrument_id_candidate": "LI_CAND_65_00",
            "legal_number_candidate": "65.00",
            "instrument_title_candidate": "قانون التأمين الإجباري الأساسي عن المرض",
            "legal_type_candidate": "law",
            "source_document_page_scope_candidate": "1-55",
            "provision_type_candidate": "article",
        },
    ],
}

CORPUS_SOURCE_DOCUMENTS = {
    "member_5.txt": {
        "source_pdf_stem": "Loi-n°27.23_05-03-2025",
        "source_document_page_scope_candidate": "4-48",
        "identity_status": "gazette_source_identified_in_assignment; instruments_unresolved",
        "provision_type_candidate": "article",
    },
    "membre_6.txt": {
        "source_pdf_stem": "القانون رقم 97.15_21-10-2024 – حق الإضراب",
        "source_document_page_scope_candidate": "51-58",
        "legal_instrument_id_candidate": "LI_CAND_97_15_DRAFT",
        "legal_number_candidate": "97.15",
        "instrument_title_candidate": (
            "ملحق 5: مشروع قانون تنظيمي رقم 97.15 بتحديد شروط وكيفيات ممارسة حق الإضراب"
        ),
        "legal_type_candidate": "organic_law",
        "identity_status": "explicit_draft_instrument_candidate",
        "provision_type_candidate": "article",
    },
}

ORDINALS = {
    "الأولى": "1",
    "الأول": "1",
    "الثانية": "2",
    "الثاني": "2",
    "الثالثة": "3",
    "الثالث": "3",
    "الرابعة": "4",
    "الرابع": "4",
    "الخامسة": "5",
    "الخامس": "5",
    "السادسة": "6",
    "السادس": "6",
    "السابعة": "7",
    "السابع": "7",
    "الثامنة": "8",
    "الثامن": "8",
    "التاسعة": "9",
    "التاسع": "9",
    "العاشرة": "10",
    "العاشر": "10",
    "الحادية عشرة": "11",
    "الحادي عشر": "11",
    "الإحدى عشرة": "11",
    "الإحدى عشر": "11",
    "الثانية عشرة": "12",
    "الثاني عشر": "12",
    "الثانية عشر": "12",
    "الثاني عشرة": "12",
    "الثالثة عشرة": "13",
    "الثالث عشر": "13",
    "الثالثة عشر": "13",
    "الثالث عشرة": "13",
    "الرابعة عشرة": "14",
    "الرابع عشر": "14",
    "الرابعة عشر": "14",
    "الرابع عشرة": "14",
    "الخامسة عشرة": "15",
    "الخامس عشر": "15",
    "السادسة عشرة": "16",
    "السادس عشر": "16",
    "السابعة عشرة": "17",
    "السابع عشر": "17",
    "الثامنة عشرة": "18",
    "الثامن عشر": "18",
    "التاسعة عشرة": "19",
    "التاسع عشر": "19",
    "الإثنى عشر": "12",
}


def relative_path(path: Path, root: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


def stable_id(prefix: str, value: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9]+", "_", Path(value).stem).strip("_").upper()
    digest = hashlib.sha256(value.encode("utf-8")).hexdigest()[:10].upper()
    return f"{prefix}_{slug[:36]}_{digest}"


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def extracted_text_path(pdf_path: Path, root: Path) -> Path:
    relative_pdf = pdf_path.relative_to(root / "pdfs")
    folder = root / "extracted_text" / relative_pdf.parent
    stem = pdf_path.stem
    if relative_pdf.parent.as_posix() == "data" and stem == "02.24_3-3-2025":
        stem += "_clean"
    return folder / f"{stem}.txt"


def load_existing_titles(root: Path) -> dict[str, str]:
    catalog_path = root / "metadata" / "all_metadata.json"
    if not catalog_path.is_file():
        return {}
    catalog = json.loads(catalog_path.read_text(encoding="utf-8-sig"))
    return {
        record["document_id"]: record["title"]
        for record in catalog.get("documents", [])
        if record.get("document_id") and record.get("title")
    }


def page_count(text_path: Path) -> int | None:
    if not text_path.is_file():
        return None
    matches = PAGE_MARKER.findall(text_path.read_text(encoding="utf-8-sig"))
    return max((int(value) for value in matches), default=None)


def title_type_candidate(title: str) -> str | None:
    if "مرسوم" in title:
        return "decree"
    if "ظهير" in title:
        return "dahir_or_enacting_instrument"
    if "قانون تنظيمي" in title:
        return "organic_law"
    if "قانون" in title:
        return "law"
    return None


def normalize_text(value: str) -> str:
    return WHITESPACE.sub(" ", value).strip()


def official_gazette_number(text: str) -> str | None:
    excerpt = text[:12000].translate(ARABIC_DIGITS)
    match = re.search(r"(?:عدد\s*(\d{4})|(\d{4})\s*عدد)", excerpt)
    if not match:
        return None
    return match.group(1) or match.group(2)


def source_page_blocks(text: str) -> list[tuple[int, str]]:
    pages: list[tuple[int, str]] = []
    current_page: int | None = None
    lines: list[str] = []
    for line in text.splitlines():
        page_marker = PAGE_MARKER.match(line)
        source_marker = PAGE_SOURCE_MARKER.match(line)
        marker = page_marker or source_marker
        if marker:
            if current_page is not None:
                pages.append((current_page, normalize_text(" ".join(lines))))
            current_page = int(marker.group(1))
            lines = []
            continue
        if re.fullmatch(r"\s*={3,}\s*", line):
            continue
        lines.append(line)
    if current_page is not None:
        pages.append((current_page, normalize_text(" ".join(lines))))
    return pages


def matched_page_range(
    chunk_text: str, pages: list[tuple[int, str]]
) -> tuple[int | None, int | None]:
    normalized_chunk = normalize_text(chunk_text)
    offsets: list[tuple[int, int, int]] = []
    joined_parts: list[str] = []
    position = 0
    for page, text in pages:
        if joined_parts:
            position += 1
        start = position
        joined_parts.append(text)
        position += len(text)
        offsets.append((start, position, page))
    joined = " ".join(joined_parts)
    start = joined.find(normalized_chunk)
    if start < 0:
        return None, None
    end = start + len(normalized_chunk)
    matched_pages = [
        page
        for page_start, page_end, page in offsets
        if page_start < end and page_end > start
    ]
    if not matched_pages:
        return None, None
    return matched_pages[0], matched_pages[-1]


def instrument_candidate(title: str, fallback: str = "") -> tuple[str | None, str | None]:
    match = LAW_NUMBER.search(title) or LAW_NUMBER.search(fallback)
    if not match:
        return None, None
    number = match.group(1)
    suffix = "_DRAFT" if "مشروع" in title else ""
    key = number.replace(".", "_")
    return f"LI_CAND_{key}{suffix}", number


def normalize_article_number(raw: object) -> tuple[str | None, str, str | None]:
    if raw is None or not str(raw).strip():
        return None, "missing", None
    value = WHITESPACE.sub(" ", str(raw).translate(ARABIC_DIGITS)).strip()
    if value.isdigit():
        return value, "normalized_digits", value
    if value in ORDINALS:
        return ORDINALS[value], "normalized_known_ordinal", ORDINALS[value]
    if value in {"فريدة", "الفريدة"}:
        return "unique", "recognized_special_unique_article", None
    if re.fullmatch(r"\d+\s+(?:المكرر|مكرر|المكررة)(?:\s+.+)?", value):
        return value, "repeated_article_needs_review", None
    return value, "label_needs_review", None


def add_instrument_candidate(
    instrument_rows: dict[str, dict],
    candidate_id: str,
    number: str,
    title: str,
    legal_type: str,
    source_pdf_path: str = "",
    chunk_source: str = "",
    identity_status: str = "candidate_source_title_not_legal_reviewed",
    notes: str = "",
) -> None:
    instrument = instrument_rows.setdefault(
        candidate_id,
        {
            "legal_instrument_id_candidate": candidate_id,
            "legal_number_candidate": number,
            "instrument_title_candidate": title,
            "title_aliases_observed": set(),
            "legal_type_candidate": legal_type,
            "source_pdf_paths": set(),
            "chunk_sources": set(),
            "identity_status": identity_status,
            "notes": notes,
        },
    )
    instrument["title_aliases_observed"].add(title)
    instrument["source_pdf_paths"].add(source_pdf_path)
    instrument["chunk_sources"].add(chunk_source)
    if not instrument["legal_type_candidate"] and legal_type:
        instrument["legal_type_candidate"] = legal_type
    if identity_status != "candidate_source_title_not_legal_reviewed":
        instrument["identity_status"] = identity_status
    if notes and notes not in instrument["notes"]:
        instrument["notes"] = "; ".join(filter(None, (instrument["notes"], notes)))


def resolve_reference(
    raw_reference: str,
    root: Path,
    known_text_paths: dict[str, list[Path]],
) -> tuple[str | None, str]:
    if not raw_reference:
        return None, "missing"
    raw_path = Path(raw_reference)
    if raw_path.is_absolute() and raw_path.is_file():
        try:
            return relative_path(raw_path, root), "resolved_exact_path"
        except ValueError:
            return None, "outside_repository"
    candidate = root / raw_path
    if candidate.is_file():
        return relative_path(candidate, root), "resolved_exact_path"
    raw_parts = [
        part.casefold()
        for part in raw_reference.replace("\\", "/").split("/")
        if part and part != "."
    ]
    suffix_matches: list[tuple[int, Path]] = []
    for paths in known_text_paths.values():
        for path in paths:
            local_parts = [
                part.casefold()
                for part in relative_path(path, root).split("/")
                if part
            ]
            shared = 0
            for raw_part, local_part in zip(reversed(raw_parts), reversed(local_parts)):
                if raw_part != local_part:
                    break
                shared += 1
            if shared >= 2:
                suffix_matches.append((shared, path))
    if suffix_matches:
        longest_suffix = max(length for length, _ in suffix_matches)
        matches = sorted(
            {
                path
                for length, path in suffix_matches
                if length == longest_suffix
            }
        )
        if len(matches) == 1:
            return relative_path(matches[0], root), "resolved_by_unique_path_suffix"
        return None, "ambiguous_path_suffix"
    matches = known_text_paths.get(raw_path.name, [])
    if len(matches) == 1:
        return relative_path(matches[0], root), "resolved_by_unique_basename"
    if len(matches) > 1:
        return None, "ambiguous_basename"
    return None, "unresolved"


def write_csv(path: Path, fieldnames: tuple[str, ...], rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Inventory legal sources and create a non-destructive normalized metadata snapshot."
    )
    parser.add_argument("--root", type=Path, default=PROJECT_ROOT)
    args = parser.parse_args()
    root = args.root.resolve()
    output_dir = root / OUTPUT_DIR
    output_dir.mkdir(parents=True, exist_ok=True)

    title_catalog = load_existing_titles(root)
    pdf_paths = sorted((root / "pdfs").rglob("*.pdf"))
    extracted_texts = list((root / "extracted_text").rglob("*.txt"))
    known_text_paths: dict[str, list[Path]] = defaultdict(list)
    for path in extracted_texts:
        known_text_paths[path.name].append(path)

    documents: list[dict] = []
    pdf_hash_groups: dict[str, list[str]] = defaultdict(list)
    pdf_by_text_path: dict[str, dict] = {}
    pdf_by_stem: dict[str, dict] = {}
    instrument_rows: dict[str, dict] = {}

    for pdf_path in pdf_paths:
        pdf_rel = relative_path(pdf_path, root)
        document_id = stable_id("DOC", pdf_rel)
        text_path = extracted_text_path(pdf_path, root)
        text_rel = relative_path(text_path, root) if text_path.is_file() else ""
        catalog_title = title_catalog.get(pdf_path.stem, pdf_path.stem)
        extracted_text = (
            text_path.read_text(encoding="utf-8-sig")
            if text_path.is_file()
            else ""
        )
        gazette_number = (
            official_gazette_number(extracted_text)
            if pdf_path.parent.name == "official_gazette"
            else None
        )
        extracted_pages = page_count(text_path) if text_rel else None
        is_gazette_issue = (
            pdf_path.parent.name == "official_gazette"
            and gazette_number is not None
            and extracted_pages is not None
            and extracted_pages > 4
        )
        title = (
            f"الجريدة الرسمية، العدد {gazette_number}"
            if is_gazette_issue
            else catalog_title
        )
        candidate_id, number = instrument_candidate(title, pdf_path.stem)
        if is_gazette_issue:
            candidate_id = number = None
        digest = file_sha256(pdf_path)
        pdf_hash_groups[digest].append(document_id)
        record = {
            "document_id": document_id,
            "source_pdf": pdf_rel,
            "source_collection": pdf_path.parent.name,
            "document_title_observed": title,
            "title_origin": (
                "extracted_gazette_header"
                if is_gazette_issue
                else "existing_local_catalog"
                if pdf_path.stem in title_catalog
                else "filename"
            ),
            "source_type": (
                "official_gazette_issue"
                if is_gazette_issue
                else "official_gazette_extract"
                if pdf_path.parent.name == "official_gazette"
                else "legal_text_pdf"
            ),
            "legal_instrument_id_candidate": candidate_id or "",
            "legal_number_candidate": number or "",
            "legal_type_candidate": title_type_candidate(title) or "",
            "official_gazette_number_candidate": gazette_number or "",
            "identity_status": (
                "gazette_issue_identified_from_header"
                if is_gazette_issue
                else "source_title_candidate_not_legal_reviewed"
                if candidate_id
                else "document_title_observed_identity_unresolved"
            ),
            "extracted_text": text_rel,
            "extraction_status": "extracted" if text_rel else "missing",
            "extracted_page_count": extracted_pages if extracted_pages else "",
            "sha256": digest,
            "duplicate_pdf_document_ids": "",
        }
        documents.append(record)
        pdf_by_stem[pdf_path.stem] = record
        if text_rel:
            pdf_by_text_path[text_rel] = record

        candidate_id, number = instrument_candidate(catalog_title, pdf_path.stem)
        if is_gazette_issue and number == "97.15" and "مشروع قانون تنظيمي" in extracted_text:
            candidate_id = number = None
            record["identity_status"] = (
                "gazette_issue_identified; filename_number_occurs_only_in_draft_annex"
            )
        if candidate_id:
            in_gazette_content = is_gazette_issue and number in extracted_text.translate(
                ARABIC_DIGITS
            )
            if not is_gazette_issue or in_gazette_content:
                add_instrument_candidate(
                    instrument_rows,
                    candidate_id,
                    number,
                    catalog_title,
                    title_type_candidate(catalog_title) or "",
                    pdf_rel,
                    identity_status=(
                        "candidate_number_observed_in_gazette_issue"
                        if is_gazette_issue
                        else "candidate_source_title_not_legal_reviewed"
                    ),
                    notes=(
                        "Le PDF est un numéro de Gazette contenant plusieurs instruments; "
                        "le candidat est identifié à partir du titre local et de son contenu."
                        if is_gazette_issue
                        else (
                            "Candidat issu du titre du PDF; l'identité juridique et la version "
                            "ne sont pas validées."
                        )
                    ),
                )

    for record in documents:
        duplicate_ids = pdf_hash_groups[record["sha256"]]
        if len(duplicate_ids) > 1:
            record["duplicate_pdf_document_ids"] = ";".join(duplicate_ids)

    chunk_files = sorted((root / "chunks").glob("*.jsonl"))
    normalized_chunks: list[dict] = []
    chunk_source_rows: list[dict] = []
    chunk_jsonl_by_id: dict[str, str] = {}
    article_normalization_counts: Counter[str] = Counter()
    article_id_status_counts: Counter[str] = Counter()
    source_resolution_counts: Counter[str] = Counter()
    raw_article_counts: Counter[str] = Counter()
    exact_texts: Counter[str] = Counter()
    missing_fields: Counter[str] = Counter()
    chunk_id_counts: Counter[str] = Counter()
    corpus_cache: dict[str, dict] = {}

    for chunk_path in chunk_files:
        chunk_rel = relative_path(chunk_path, root)
        rows = [
            json.loads(line)
            for line in chunk_path.read_text(encoding="utf-8-sig").splitlines()
            if line.strip()
        ]
        source_files = sorted(
            {
                str((row.get("metadata") or {}).get("source_file") or "")
                for row in rows
            }
        )
        raw_references = sorted(
            {
                str((row.get("metadata") or {}).get("source_reference") or "")
                for row in rows
            }
        )
        titles = sorted(
            {
                str((row.get("metadata") or {}).get("document_title") or "")
                for row in rows
            }
        )

        resolved_references = [
            resolve_reference(reference, root, known_text_paths)
            for reference in raw_references
        ]
        resolved_paths = sorted({path for path, status in resolved_references if path})
        resolution_statuses = sorted({status for _, status in resolved_references})
        source_row = {
            "chunk_source_id": stable_id("CSRC", chunk_rel),
            "chunk_jsonl": chunk_rel,
            "chunk_count": len(rows),
            "source_file_values_raw": " | ".join(source_files),
            "source_references_raw": " | ".join(raw_references),
            "source_references_resolved": " | ".join(resolved_paths),
            "reference_resolution_status": " | ".join(resolution_statuses),
            "source_document_ids_candidates": "",
            "instrument_ids_candidates": "",
            "document_titles_observed": " | ".join(titles),
            "identity_status": "",
            "provision_label_conflict_groups": 0,
            "chunks_in_provision_label_conflict_groups": 0,
        }
        chunk_source_rows.append(source_row)
        assigned_document_ids: set[str] = set()
        assigned_instrument_ids: set[str] = set()
        unresolved_instrument_chunks = 0

        for row in rows:
            chunk_jsonl_by_id[str(row.get("chunk_id") or "")] = chunk_rel
            metadata = row.get("metadata") or {}
            raw_number = metadata.get("article_number")
            normalized_number, number_status, article_key = normalize_article_number(
                raw_number
            )
            article_normalization_counts[number_status] += 1
            raw_article_counts[str(raw_number or "")] += 1
            exact_texts[str(row.get("text") or "").strip()] += 1
            chunk_id_counts[str(row.get("chunk_id") or "")] += 1
            for required in (
                "source_file",
                "document_title",
                "law_name",
                "article_number",
                "language",
            ):
                if metadata.get(required) in (None, ""):
                    missing_fields[required] += 1

            reference = str(metadata.get("source_reference") or "")
            resolved_reference, resolution_status = resolve_reference(
                reference, root, known_text_paths
            )
            source_file = str(metadata.get("source_file") or "")
            source_document = None
            source_segment = None
            source_position = None
            exact_page_start, exact_page_end = None, None
            source_link_status = "unresolved_source_document"
            source_identity_status = "instrument_unresolved"
            source_page_scope = None
            provision_type = None

            if source_file in CORPUS_SOURCE_SEGMENTS:
                corpus_path = root / resolved_reference if resolved_reference else None
                if corpus_path and corpus_path.is_file():
                    cache_key = str(corpus_path)
                    if cache_key not in corpus_cache:
                        raw_source = corpus_path.read_text(encoding="utf-8-sig")
                        normalized_source = normalize_text(raw_source)
                        specs = CORPUS_SOURCE_SEGMENTS[source_file]
                        boundaries = [0]
                        for spec in specs[1:]:
                            anchor_position = normalized_source.find(spec["anchor"])
                            if anchor_position <= boundaries[-1]:
                                boundaries = []
                                break
                            boundaries.append(anchor_position)
                        if boundaries:
                            segments = [
                                {
                                    **spec,
                                    "start": boundaries[index],
                                    "end": (
                                        boundaries[index + 1]
                                        if index + 1 < len(boundaries)
                                        else len(normalized_source)
                                    ),
                                }
                                for index, spec in enumerate(specs)
                            ]
                        else:
                            segments = []
                        corpus_cache[cache_key] = {
                            "text": normalized_source,
                            "segments": segments,
                            "cursor": 0,
                        }
                    corpus = corpus_cache[cache_key]
                    normalized_chunk = normalize_text(str(row.get("text") or ""))
                    source_position = corpus["text"].find(
                        normalized_chunk, corpus["cursor"]
                    )
                    if source_position < 0:
                        source_position = corpus["text"].find(normalized_chunk)
                    if source_position >= 0:
                        corpus["cursor"] = source_position + len(normalized_chunk)
                        source_segment = next(
                            (
                                segment
                                for segment in corpus["segments"]
                                if segment["start"]
                                <= source_position
                                < segment["end"]
                            ),
                            None,
                        )
                if source_segment:
                    source_document = pdf_by_stem.get(
                        source_segment["source_pdf_stem"]
                    )
                    source_page_scope = source_segment[
                        "source_document_page_scope_candidate"
                    ]
                    provision_type = source_segment["provision_type_candidate"]
                    source_identity_status = (
                        "source_heading_and_assignment_candidate_version_unreviewed"
                    )
                    source_link_status = (
                        "assignment_manifest_and_text_segment_match"
                        if source_position is not None
                        else "assignment_manifest_segment_text_unmatched"
                    )
                    candidate_id = source_segment[
                        "legal_instrument_id_candidate"
                    ]
                    add_instrument_candidate(
                        instrument_rows,
                        candidate_id,
                        source_segment["legal_number_candidate"],
                        source_segment["instrument_title_candidate"],
                        source_segment["legal_type_candidate"],
                        source_document["source_pdf"] if source_document else "",
                        chunk_rel,
                        identity_status=(
                            "source_heading_and_assignment_candidate_version_unreviewed"
                        ),
                        notes=(
                            "Numéro et section identifiés dans le corpus nettoyé et le "
                            "manifeste d'affectation; version consolidée à confirmer."
                        ),
                    )
                else:
                    candidate_id = None
                    source_identity_status = "aggregated_source_segment_unresolved"
                    source_link_status = "source_text_position_or_boundary_unmatched"
            elif source_file in CORPUS_SOURCE_DOCUMENTS:
                source_spec = CORPUS_SOURCE_DOCUMENTS[source_file]
                source_document = pdf_by_stem.get(source_spec["source_pdf_stem"])
                source_page_scope = source_spec[
                    "source_document_page_scope_candidate"
                ]
                candidate_id = source_spec.get("legal_instrument_id_candidate")
                provision_type = source_spec["provision_type_candidate"]
                source_identity_status = source_spec["identity_status"]
                source_link_status = "assignment_manifest_source_document"
                if source_file == "membre_6.txt":
                    if resolved_reference:
                        source_text = (root / resolved_reference).read_text(
                            encoding="utf-8-sig"
                        )
                        exact_page_start, exact_page_end = matched_page_range(
                            str(row.get("text") or ""),
                            source_page_blocks(source_text),
                        )
                    else:
                        exact_page_start, exact_page_end = None, None
                    if exact_page_start is not None:
                        source_link_status = "assignment_manifest_and_text_page_match"
                    if candidate_id and source_document:
                        add_instrument_candidate(
                            instrument_rows,
                            candidate_id,
                            source_spec["legal_number_candidate"],
                            source_spec["instrument_title_candidate"],
                            source_spec["legal_type_candidate"],
                            source_document["source_pdf"],
                            chunk_rel,
                            identity_status="explicit_draft_instrument_candidate",
                            notes=(
                                "Le texte observé est un projet en annexe de la Gazette 7345; "
                                "ne pas le confondre avec la loi finale."
                            ),
                        )
                else:
                    exact_page_start, exact_page_end = None, None
            elif resolved_reference in pdf_by_text_path:
                source_document = pdf_by_text_path[resolved_reference]
                candidate_id = source_document["legal_instrument_id_candidate"] or None
                source_link_status = "matched_inventory_extracted_text"
                if candidate_id:
                    source_identity_status = (
                        "source_document_title_candidate_version_unreviewed"
                    )
                    provision_type = "article"
                else:
                    source_identity_status = (
                        "multi_instrument_source_document_identity_unresolved"
                    )
                exact_page_start, exact_page_end = None, None
            else:
                candidate_id = None
                exact_page_start, exact_page_end = None, None

            source_document_id = (
                source_document["document_id"] if source_document else None
            )
            if source_document_id:
                assigned_document_ids.add(source_document_id)
            if candidate_id:
                assigned_instrument_ids.add(candidate_id)
            else:
                unresolved_instrument_chunks += 1
            if candidate_id and source_document:
                add_instrument_candidate(
                    instrument_rows,
                    candidate_id,
                    str(
                        source_segment["legal_number_candidate"]
                        if source_segment
                        else source_spec["legal_number_candidate"]
                        if source_file in CORPUS_SOURCE_DOCUMENTS
                        else source_document["legal_number_candidate"]
                    ),
                    str(
                        source_segment["instrument_title_candidate"]
                        if source_segment
                        else source_spec["instrument_title_candidate"]
                        if source_file in CORPUS_SOURCE_DOCUMENTS
                        else source_document["document_title_observed"]
                    ),
                    str(
                        source_segment["legal_type_candidate"]
                        if source_segment
                        else source_spec["legal_type_candidate"]
                        if source_file in CORPUS_SOURCE_DOCUMENTS
                        else source_document["legal_type_candidate"]
                    ),
                    source_document["source_pdf"],
                    chunk_rel,
                    identity_status=source_identity_status,
                )

            chapter = metadata.get("chapter")
            section = metadata.get("section")
            raw_page_range = metadata.get("page_range")
            page_match = re.fullmatch(r"\s*(\d+)(?:\s*-\s*(\d+))?\s*", str(raw_page_range or ""))
            page_start = int(page_match.group(1)) if page_match else None
            page_end = int(page_match.group(2) or page_match.group(1)) if page_match else None
            page_status = (
                "single_source_page_candidate"
                if page_match and page_start == page_end
                else "range_not_verified"
                if page_match
                else "missing_or_unparseable"
            )
            if exact_page_start is not None:
                page_start = exact_page_start
                page_end = exact_page_end
                page_status = "matched_cleaned_source_page_markers"

            normalized_metadata = {
                "source_file_raw": metadata.get("source_file"),
                "source_reference_raw": reference or None,
                "source_reference_relative_candidate": resolved_reference,
                "source_reference_resolution_status": resolution_status,
                "source_document_id_candidate": source_document_id,
                "source_document_link_status": source_link_status,
                "source_document_page_scope_candidate": source_page_scope,
                "document_title_raw": metadata.get("document_title"),
                "law_name_raw": metadata.get("law_name"),
                "legal_instrument_id_candidate": candidate_id,
                "legal_instrument_identity_status": source_identity_status,
                "provision_type_candidate": provision_type,
                "article_number_raw": raw_number,
                "article_number_normalized_candidate": normalized_number,
                "article_number_normalization_status": number_status,
                "article_number_key_candidate": article_key,
                "article_id_candidate": None,
                "article_id_status": (
                    "pending_chunk_group_check"
                    if provision_type == "article"
                    else "provision_type_is_chapter"
                    if provision_type == "chapter"
                    else "instrument_unresolved"
                ),
                "provision_id_candidate": None,
                "provision_id_status": "pending_chunk_group_check",
                "chapter_raw": chapter,
                "chapter_normalized_candidate": (
                    WHITESPACE.sub(" ", str(chapter)).strip() if chapter else None
                ),
                "section_raw": section,
                "section_normalized_candidate": (
                    WHITESPACE.sub(" ", str(section)).strip() if section else None
                ),
                "language_raw": metadata.get("language"),
                "page_range_raw": raw_page_range,
                "page_start_candidate": page_start,
                "page_end_candidate": page_end,
                "page_status": page_status,
            }
            normalized_chunks.append(
                {
                    "chunk_id": row.get("chunk_id"),
                    "text": row.get("text"),
                    "chunk_index": row.get("chunk_index"),
                    "part_index": row.get("part_index"),
                    "metadata_raw": metadata,
                    "metadata_normalized": normalized_metadata,
                }
            )
            source_resolution_counts[resolution_status] += 1
        source_row["source_document_ids_candidates"] = " | ".join(
            sorted(assigned_document_ids)
        )
        source_row["instrument_ids_candidates"] = " | ".join(
            sorted(assigned_instrument_ids)
        )
        source_row["identity_status"] = (
            "multiple_instruments_unresolved"
            if unresolved_instrument_chunks == len(rows)
            else "partially_identified"
            if unresolved_instrument_chunks
            else "source_and_instrument_candidates_assigned"
        )

    article_groups: dict[
        tuple[str, str, str, str, str], dict[tuple[str, str], list[dict]]
    ] = defaultdict(lambda: defaultdict(list))
    for row in normalized_chunks:
        metadata = row["metadata_normalized"]
        candidate_id = metadata["legal_instrument_id_candidate"]
        article_key = metadata["article_number_key_candidate"]
        provision_type = metadata["provision_type_candidate"]
        if candidate_id and article_key and provision_type in {"article", "chapter"}:
            source_file = str(metadata["source_file_raw"] or "")
            source_document_id = str(
                metadata["source_document_id_candidate"] or ""
            )
            context = (
                str(metadata["chapter_normalized_candidate"] or ""),
                str(metadata["section_normalized_candidate"] or ""),
            )
            article_groups[
                (candidate_id, provision_type, article_key, source_file, source_document_id)
            ][context].append(row)

    provision_id_conflict_groups = 0
    provision_id_conflict_chunks = 0
    source_collision_counts: dict[str, Counter[str]] = defaultdict(Counter)
    for (
        candidate_id,
        provision_type,
        article_key,
        source_file,
        source_document_id,
    ), context_groups in article_groups.items():
        repeated_across_contexts = len(context_groups) > 1
        for context, group in context_groups.items():
            unresolved_context = repeated_across_contexts and not any(context)
            part_indices = [row.get("part_index") for row in group]
            valid_parts = (
                all(isinstance(part, int) and part >= 1 for part in part_indices)
                and sorted(part_indices) == list(range(1, len(part_indices) + 1))
            )
            if valid_parts and not unresolved_context:
                id_type = "ART" if provision_type == "article" else "CHAPTER"
                provision_id = f"{candidate_id}_{id_type}_{article_key}"
                if repeated_across_contexts:
                    context_digest = hashlib.sha256(
                        "|".join(context).encode("utf-8")
                    ).hexdigest()[:8].upper()
                    provision_id += f"_CTX_{context_digest}"
                for row in group:
                    metadata = row["metadata_normalized"]
                    metadata["provision_id_candidate"] = provision_id
                    metadata["provision_id_status"] = (
                        "candidate_unique_part_sequence"
                    )
                    if provision_type == "article":
                        metadata["article_id_candidate"] = provision_id
                        metadata["article_id_status"] = (
                            "candidate_unique_part_sequence"
                        )
            else:
                provision_id_conflict_groups += 1
                provision_id_conflict_chunks += len(group)
                chunk_paths = {
                    chunk_jsonl_by_id.get(str(row.get("chunk_id") or ""), "")
                    for row in group
                }
                for chunk_path in chunk_paths:
                    if chunk_path:
                        source_collision_counts[chunk_path]["groups"] += 1
                        source_collision_counts[chunk_path]["chunks"] += len(group)
                for row in group:
                    metadata = row["metadata_normalized"]
                    metadata["provision_id_status"] = (
                        "repeated_unscoped_provision_label_needs_review"
                        if unresolved_context
                        else "repeated_or_nonsequential_provision_label_needs_review"
                    )
                    if provision_type == "article":
                        metadata["article_id_status"] = (
                            "repeated_or_nonsequential_article_label_needs_review"
                        )

    for row in normalized_chunks:
        metadata = row["metadata_normalized"]
        if metadata["article_id_status"] == "pending_chunk_group_check":
            metadata["article_id_status"] = (
                "article_number_needs_review"
                if metadata["legal_instrument_id_candidate"]
                else "instrument_unresolved"
            )
        if metadata["provision_id_status"] == "pending_chunk_group_check":
            metadata["provision_id_status"] = (
                "provision_number_needs_review"
                if metadata["legal_instrument_id_candidate"]
                else "instrument_unresolved"
            )
        if metadata["provision_type_candidate"] == "chapter":
            metadata["article_id_status"] = "provision_type_is_chapter"
    article_id_status_counts.update(
        row["metadata_normalized"]["article_id_status"]
        for row in normalized_chunks
    )

    for source_row in chunk_source_rows:
        collision_counts = source_collision_counts.get(source_row["chunk_jsonl"])
        if collision_counts:
            source_row["provision_label_conflict_groups"] = collision_counts["groups"]
            source_row["chunks_in_provision_label_conflict_groups"] = collision_counts[
                "chunks"
            ]
            source_row["identity_status"] = "provision_label_collisions"

    instrument_output = []
    for instrument in instrument_rows.values():
        instrument_output.append(
            {
                **{
                    key: value
                    for key, value in instrument.items()
                    if key not in {"title_aliases_observed", "source_pdf_paths", "chunk_sources"}
                },
                "title_aliases_observed": " | ".join(
                    sorted(instrument["title_aliases_observed"])
                ),
                "source_pdf_paths": " | ".join(sorted(instrument["source_pdf_paths"])),
                "chunk_sources": " | ".join(sorted(filter(None, instrument["chunk_sources"]))),
            }
        )
    instrument_output.sort(
        key=lambda item: (
            item["legal_instrument_id_candidate"] or "ZZZ_UNRESOLVED",
            item["instrument_title_candidate"],
        )
    )

    write_csv(
        output_dir / "source_inventory.csv",
        (
            "document_id",
            "source_pdf",
            "source_collection",
            "document_title_observed",
            "title_origin",
            "source_type",
            "legal_instrument_id_candidate",
            "legal_number_candidate",
            "legal_type_candidate",
            "identity_status",
            "official_gazette_number_candidate",
            "extracted_text",
            "extraction_status",
            "extracted_page_count",
            "sha256",
            "duplicate_pdf_document_ids",
        ),
        documents,
    )
    write_csv(
        output_dir / "chunk_source_inventory.csv",
        (
            "chunk_source_id",
            "chunk_jsonl",
            "chunk_count",
            "source_file_values_raw",
            "source_references_raw",
            "source_references_resolved",
            "reference_resolution_status",
            "source_document_ids_candidates",
            "instrument_ids_candidates",
            "document_titles_observed",
            "identity_status",
            "provision_label_conflict_groups",
            "chunks_in_provision_label_conflict_groups",
        ),
        chunk_source_rows,
    )
    write_csv(
        output_dir / "instrument_candidates.csv",
        (
            "legal_instrument_id_candidate",
            "legal_number_candidate",
            "instrument_title_candidate",
            "title_aliases_observed",
            "legal_type_candidate",
            "source_pdf_paths",
            "chunk_sources",
            "identity_status",
            "notes",
        ),
        instrument_output,
    )
    with (output_dir / "normalized_chunks.jsonl").open(
        "w", encoding="utf-8", newline="\n"
    ) as output:
        for row in normalized_chunks:
            output.write(json.dumps(row, ensure_ascii=False) + "\n")

    duplicate_text_groups = sum(1 for count in exact_texts.values() if count > 1)
    duplicate_text_chunks = sum(count - 1 for count in exact_texts.values() if count > 1)
    duplicate_chunk_ids = sum(count - 1 for count in chunk_id_counts.values() if count > 1)
    unresolved_chunk_instruments = sum(
        row["metadata_normalized"]["legal_instrument_id_candidate"] is None
        for row in normalized_chunks
    )
    null_fields = (
        "source_reference_relative_candidate",
        "source_document_id_candidate",
        "legal_instrument_id_candidate",
        "article_number_key_candidate",
        "article_id_candidate",
        "page_start_candidate",
        "page_end_candidate",
    )
    null_counts = {
        field: sum(
            row["metadata_normalized"][field] in (None, "")
            for row in normalized_chunks
        )
        for field in null_fields
    }
    provision_id_status_counts = Counter(
        row["metadata_normalized"]["provision_id_status"]
        for row in normalized_chunks
    )
    unmatched_aggregate_chunks = sum(
        row["metadata_normalized"]["source_document_link_status"]
        == "source_text_position_or_boundary_unmatched"
        for row in normalized_chunks
    )
    exact_page_chunks = sum(
        row["metadata_normalized"]["page_status"]
        == "matched_cleaned_source_page_markers"
        for row in normalized_chunks
    )
    issue_documents = [
        document
        for document in documents
        if document["source_type"] == "official_gazette_issue"
    ]
    gazette_extracts_with_number = sum(
        document["source_type"] == "official_gazette_extract"
        and bool(document["official_gazette_number_candidate"])
        for document in documents
    )
    collision_summary = "; ".join(
        f"{source_row['chunk_jsonl']}: "
        f"{source_row['provision_label_conflict_groups']} groupes/"
        f"{source_row['chunks_in_provision_label_conflict_groups']} chunks"
        for source_row in chunk_source_rows
        if source_row["provision_label_conflict_groups"]
    ) or "aucun groupe bloqué après prise en compte du contexte"
    report = f"""# Inventaire et normalisation des métadonnées — étapes 1 et 2

Généré par `python scripts/prepare_kg_metadata.py`.

## Périmètre

Cette livraison couvre uniquement l'inventaire des sources et la préparation d'une copie normalisée des métadonnées. Les fichiers originaux sous `chunks/` ne sont pas modifiés. Aucun nœud sémantique, aucune relation juridique, aucune ontologie et aucune base Neo4j ne sont construits ici.

## Inventaire mesuré

- PDF inventoriés : {len(documents)}
- PDF avec texte extrait trouvé : {sum(d["extraction_status"] == "extracted" for d in documents)}
- Numéros de Gazette identifiés pour des issues complètes : {len(issue_documents)}
- Extraits de Gazette avec numéro candidat : {gazette_extracts_with_number}
- Fichiers JSONL de chunks inventoriés : {len(chunk_source_rows)}
- Chunks copiés dans l'instantané normalisé : {len(normalized_chunks)}
- Groupes d'identifiants de disposition candidats bloqués par des collisions/non-séquences : {provision_id_conflict_groups} ({provision_id_conflict_chunks} chunks)
- Chunks dont la page est localisée par les marqueurs du corpus nettoyé : {exact_page_chunks}
- Chunks sans instrument candidat : {unresolved_chunk_instruments}
- Chunks agrégés sans segment source attribuable par correspondance textuelle : {unmatched_aggregate_chunks}
- Groupes de PDF de hash identique : {sum(1 for ids in pdf_hash_groups.values() if len(ids) > 1)}
- Identifiants de chunk dupliqués : {duplicate_chunk_ids}
- Groupes de textes de chunk identiques : {duplicate_text_groups} ({duplicate_text_chunks} occurrences supplémentaires)

## Contrôles de normalisation

- Valeurs de numéro de disposition : {dict(sorted(article_normalization_counts.items()))}
- Statuts des identifiants d'article : {dict(sorted(article_id_status_counts.items()))}
- Statuts des identifiants de disposition : {dict(sorted(provision_id_status_counts.items()))}
- Résolution des références source : {dict(sorted(source_resolution_counts.items()))}
- Champs obligatoires absents des métadonnées d'origine : {dict(sorted(missing_fields.items()))}
- Valeurs nulles restantes par champ : {null_counts}

Les liens `DOC_*` sont des candidats de provenance documentaire : les liens issus des manifestes sont distingués des références exactes au texte extrait. Les identifiants `LI_CAND_*` restent candidats et ne constituent pas des identités juridiques validées.

Les numéros arabes écrits en chiffres sont convertis en chiffres ASCII. Les formes ordinales explicitement listées sont converties en numéro candidat. « فريدة » est reconnue comme libellé spécial d'article unique, sans être convertie en numéro numérique. Les formes « المكرر » avec occurrence et les autres variantes ambiguës restent sans clé numérique.

Les pages 51–58 de l'annexe 97.15 sont associées à la Gazette 7345 et leur page est calculée à partir des marqueurs `SOURCE`. Les portées de pages des manifestes pour les autres corpus décrivent la source affectée, pas la page exacte de chaque chunk. Une plage comme `1-108` reste une portée non vérifiée.

## Fichiers produits

- `source_inventory.csv` : inventaire des PDF, texte associé, titres observés, empreinte et candidats d'identité.
- `chunk_source_inventory.csv` : fichiers JSONL, références brutes, documents sources candidats et résolution de provenance.
- `instrument_candidates.csv` : catalogue des candidats effectivement étayés, sans fusion juridique définitive.
- `normalized_chunks.jsonl` : copie des chunks avec `metadata_raw` intact et `metadata_normalized` séparé.
- `README.md` : dictionnaire des champs et règles de traitement.

## Incertitudes conservées

- `member_5.txt` est relié à la Gazette 7383 par le manifeste, mais ses 151 chunks traversent plusieurs instruments; aucun instrument unique n'est attribué.
- Collisions de numéros de disposition bloquées : {collision_summary}. Les identifiants qui se répètent dans des parties distinctes sont séparés par leur contexte structurel observé.
- Les formes « المكرر » avec occurrence (28 chunks), les identifiants article sans instrument candidat et les pages individuelles non localisables restent sans clé canonique.
- Les 109 dispositions du texte 1.72.184 sont des chapitres (« الفصل »), pas des articles; leurs candidats sont conservés comme `provision_id_candidate`.
- Les versions consolidées et dates d'effet ne sont pas interprétées au-delà des preuves disponibles.
- Les doublons potentiels sont signalés; aucun fichier ni chunk n'est fusionné ou supprimé automatiquement.
"""
    (output_dir / "normalization_report.md").write_text(report, encoding="utf-8")
    print(
        json.dumps(
            {
                "output_dir": relative_path(output_dir, root),
                "documents": len(documents),
                "chunks": len(normalized_chunks),
                "instrument_candidate_rows": len(instrument_output),
                "chunks_without_instrument_candidate": unresolved_chunk_instruments,
                "article_normalization": dict(article_normalization_counts),
                "source_reference_resolution": dict(source_resolution_counts),
                "null_counts": null_counts,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
