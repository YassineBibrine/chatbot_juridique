"""Chunk cleaned legal text into traceable article-level JSONL records."""

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Iterable


PROJECT_ROOT = Path(__file__).resolve().parents[1]

ARTICLE_LABEL = (
    r"(?:[0-9٠-٩]+(?:\s+(?:المكررة?|مكررة?)(?:\s+"
    r"(?:مرتين|ثلاث مرات|أربع مرات|أربعة مرات|خمس مرات|ست مرات))?)?"
    r"|فريدة|"
    r"الأولى|الأول|الثانية عشرة|الثاني عشر|الثانية عشر|الثاني عشرة|"
    r"الثالثة عشرة|الثالث عشر|الثالثة عشر|الثالث عشرة|"
    r"الرابعة عشرة|الرابع عشر|الرابعة عشر|الرابع عشرة|"
    r"الخامسة عشرة|الخامس عشر|السادسة عشرة|السادس عشر|"
    r"السابعة عشرة|السابع عشر|الثامنة عشرة|الثامن عشر|"
    r"التاسعة عشرة|التاسع عشر|العاشرة|العاشر|"
    r"الثانية|الثاني|الثالثة|الثالث|الرابعة|الرابع|"
    r"الخامسة|الخامس|السادسة|السادس|السابعة|السابع|"
    r"الثامنة|الثامن|التاسعة|التاسع|الحادية عشرة|الحادي عشر|"
    r"الحادية|الحادي|الإحدى عشرة|الإحدى عشر|الإثنى عشرة|الإثنى عشر)"
)

ARTICLE_HEADER_RE = re.compile(
    rf"^\s*[«\"']?\s*(?:"
    rf"(?P<arabic_kind>المادة|مادة|الفصل)\s*(?P<arabic_label>{ARTICLE_LABEL})"
    rf"|(?P<french_kind>Article|Art\.?|Articles)\s*(?P<french_label>[0-9]+)"
    rf")(?P<tail>.*)$",
    re.IGNORECASE,
)

HEADING_RE = re.compile(
    r"^\s*(?:(?:الجزء|الكتاب|الباب|الفصل|الفرع|القسم)\b|الهوامش\s+والإحالات\b|"
    r"(?:Part(?:ie)?|Chapitre|Section|Titre|Article)\b)",
    re.IGNORECASE,
)

MARKDOWN_HEADING_RE = re.compile(
    r"#{1,6}\s*(?=(?:الجزء|الكتاب|الباب|الفصل|الفرع|القسم|الهوامش\s+والإحالات)\b|"
    r"(?:Part(?:ie)?|Chapitre|Section|Titre|Article)\b)",
    re.IGNORECASE,
)

MARKDOWN_RULE_RE = re.compile(r"(?:-{3,}|_{3,}|\*{3,})")
REPEALED_MARKER_RE = re.compile(r"^[\s*_()（）.،؛]*نسخت?[\s*_()（）.،؛]*$")

SOURCE_RE = re.compile(
    r"^\s*(?:#{1,6}\s*)?(?:---\s*)?Source\s*:\s*`?([^`|]+?)`?"
    r"\s*\|\s*Pages?\s+(.+?)\s*(?:---)?\s*$",
    re.IGNORECASE,
)
PAGE_SOURCE_RE = re.compile(r"^SOURCE\s*:\s*.+$", re.IGNORECASE)
PAGE_SEPARATOR_RE = re.compile(r"^={3,}$")
LEGAL_DOCUMENT_START_RE = re.compile(
    r"^(?:ظهير شريف رقم\b|مرسوم رقم\b|"
    r"قرار\b.*\b(?:رقم|عدد)\s*[0-9٠-٩].*\bصادر في\b|"
    r"إعلانات وبالغات\b|مجلس المنافسة\s*$)",
    re.IGNORECASE,
)
LEGAL_DOCUMENT_FOOTER_RE = re.compile(
    r"^(?:وحرر بالرباط\b|وقعه بالعطف\b|الإمضاء\s*[:：]?)",
    re.IGNORECASE,
)

def normalize_space(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    return re.sub(r"\s+", " ", text).strip()


def detect_language(text: str) -> str:
    arabic = sum("\u0600" <= char <= "\u06ff" for char in text)
    latin = sum(char.isascii() and char.isalpha() for char in text)
    if arabic > latin:
        return "ar"
    if latin > arabic:
        return "fr"
    return "unknown"


def parse_article_heading(line: str) -> tuple[str, str | None] | None:
    line = clean_markup(line).strip("«»\"'")
    match = ARTICLE_HEADER_RE.match(line)
    if not match:
        return None

    label = match.group("arabic_label") or match.group("french_label")
    kind = match.group("arabic_kind")
    if kind == "الفصل" and not label[0].isdigit() and label[0] not in "٠١٢٣٤٥٦٧٨٩":
        return None

    tail = match.group("tail").strip()
    while True:
        footnote = re.match(r"^(?:\[\^\d+\]|\(\d+\))\s*", tail)
        if not footnote:
            break
        tail = tail[footnote.end():].strip()

    if not tail or re.fullmatch(r"[:.\-–—]+", tail):
        return label, None
    if tail[0] in ":.-–—":
        inline_text = tail.lstrip(" :.-–—").strip().rstrip("»\"'")
        return label, inline_text or None
    return None


def parse_article_number(line: str) -> str | None:
    heading = parse_article_heading(line)
    return heading[0] if heading else None


def clean_markup(line: str) -> str:
    line = re.sub(r"^#{1,6}\s*", "", line)
    return normalize_space(line.replace("**", "")).strip("*").strip()


def is_markdown_table_separator(line: str) -> bool:
    if "|" not in line:
        return False
    cells = line.strip().strip("|").split("|")
    return len(cells) > 1 and all(
        re.fullmatch(r":?-{3,}:?", cell.strip()) for cell in cells
    )


def split_markdown_heading(line: str) -> list[str]:
    """Separate an inline Markdown heading from preceding article text."""
    match = MARKDOWN_HEADING_RE.search(line)
    if not match:
        return [line]
    before = MARKDOWN_RULE_RE.sub("", line[: match.start()]).strip()
    heading = clean_markup(line[match.start() :])
    return [part for part in (before, heading) if part]


def infer_document_title(lines: Iterable[str], fallback: str) -> str:
    for line in lines:
        cleaned = clean_markup(line)
        if not cleaned:
            continue
        if SOURCE_RE.match(cleaned) or PAGE_SOURCE_RE.match(cleaned) or HEADING_RE.match(cleaned):
            continue
        if parse_article_number(cleaned):
            continue
        if cleaned.startswith(("=", "-", "_")):
            continue
        if current_article_reached(lines, cleaned):
            continue
        return cleaned
    return fallback


def current_article_reached(lines: Iterable[str], target: str) -> bool:
    saw_article = False
    for line in lines:
        cleaned = clean_markup(normalize_space(line))
        if parse_article_number(cleaned):
            saw_article = True
        if cleaned == target:
            return saw_article
    return False


def split_long_text(text: str, max_chars: int, overlap_chars: int) -> list[str]:
    """Split at paragraph or sentence boundaries, with configurable overlap."""
    if len(text) <= max_chars:
        return [text]

    paragraphs = re.split(r"(?<=[.!؟。])\s+|\n+", text)
    pieces: list[str] = []
    current = ""

    for paragraph in paragraphs:
        paragraph = normalize_space(paragraph)
        if not paragraph:
            continue
        if len(current) + len(paragraph) + 1 <= max_chars:
            current = f"{current} {paragraph}".strip()
            continue
        if current:
            pieces.append(current)
            overlap = current[-overlap_chars:] if overlap_chars else ""
            current = f"{overlap} {paragraph}".strip()
        else:
            current = paragraph

        while len(current) > max_chars:
            cut = current.rfind(" ", 0, max_chars)
            if cut < max_chars // 2:
                cut = max_chars
            pieces.append(current[:cut].strip())
            overlap = current[:cut][-overlap_chars:] if overlap_chars else ""
            current = f"{overlap} {current[cut:].strip()}".strip()

    if current:
        pieces.append(current)

    return [piece for piece in pieces if len(piece) >= 20]


def stable_chunk_id(source_name: str, article_number: str | None, index: int, text: str) -> str:
    base = f"{source_name}|{article_number or ''}|{index}|{text}"
    digest = hashlib.sha256(base.encode("utf-8")).hexdigest()[:16]
    return f"{source_name}-{digest}"


def chunk_file(
    input_path: Path,
    max_chars: int,
    overlap_chars: int,
    include_repealed: bool = True,
) -> tuple[list[dict], dict]:
    lines = input_path.read_text(encoding="utf-8-sig").splitlines()
    source_file = input_path.name
    document_title = infer_document_title(lines, input_path.stem)
    source_reference = ""
    page_range = None
    current_chapter = None
    current_section = None
    current_article = None
    article_lines: list[str] = []
    pending_intro: list[str] = []
    chunks: list[dict] = []
    skipped_short_chunks = 0
    omitted_repealed_chunks = 0

    def flush_article() -> None:
        nonlocal article_lines, chunks, skipped_short_chunks, omitted_repealed_chunks
        article_lines = [
            line for line in article_lines if not is_markdown_table_separator(line)
        ]
        text = normalize_space("\n".join(article_lines))
        if not text:
            return
        article_label = current_article
        article_status = None
        if len(text) < 20:
            if article_label and REPEALED_MARKER_RE.fullmatch(text):
                if not include_repealed:
                    omitted_repealed_chunks += 1
                    article_lines = []
                    return
                text = f"{article_label}: {text}"
                article_status = "repealed"
            else:
                skipped_short_chunks += 1
                article_lines = []
                return
        for piece_index, piece in enumerate(
            split_long_text(text, max_chars, overlap_chars),
            start=1,
        ):
            chunk_index = len(chunks) + 1
            chunk_id = stable_chunk_id(source_file, article_label, chunk_index, piece)
            metadata = {
                "source_file": source_file,
                "source_reference": source_reference or input_path.as_posix(),
                "document_title": document_title,
                "law_name": document_title,
                "article_number": article_label,
                "chapter": current_chapter,
                "section": current_section,
                "language": detect_language(piece),
                "page_range": page_range,
            }
            if article_status:
                metadata["article_status"] = article_status
            chunks.append(
                {
                    "chunk_id": chunk_id,
                    "text": piece,
                    "metadata": metadata,
                    "chunk_index": chunk_index,
                    "part_index": piece_index,
                }
            )

    for raw_line in lines:
        for line in split_markdown_heading(normalize_space(raw_line)):
            if not line:
                continue
            if LEGAL_DOCUMENT_START_RE.match(line):
                flush_article()
                current_article = None
                article_lines = []
                current_chapter = None
                current_section = None
                continue
            if LEGAL_DOCUMENT_FOOTER_RE.match(line):
                flush_article()
                current_article = None
                article_lines = []
                continue
            if PAGE_SOURCE_RE.fullmatch(line) or PAGE_SEPARATOR_RE.fullmatch(line):
                continue
            if MARKDOWN_RULE_RE.fullmatch(line):
                continue

            source_match = SOURCE_RE.match(line)
            if source_match:
                flush_article()
                source_reference = source_match.group(1).strip()
                page_range = source_match.group(2).strip()
                document_title = Path(source_reference).stem
                current_article = None
                article_lines = []
                current_chapter = None
                current_section = None
                continue

            article_heading = parse_article_heading(line)
            if article_heading:
                article_number, inline_text = article_heading
                flush_article()
                current_article = article_number
                article_lines = [inline_text] if inline_text else []
                continue

            heading = clean_markup(line)
            if HEADING_RE.match(heading):
                flush_article()
                article_lines = []
                if heading.startswith(("الجزء", "الكتاب", "الباب", "الفرع", "القسم", "Part", "Chapitre", "Titre")):
                    current_chapter = heading
                    current_section = None
                else:
                    current_section = heading
                current_article = None
                continue

            if current_article:
                article_lines.append(line)
            else:
                pending_intro.append(line)

    flush_article()

    if pending_intro and not chunks:
        for piece_index, piece in enumerate(
            split_long_text(normalize_space("\n".join(pending_intro)), max_chars, overlap_chars),
            start=1,
        ):
            chunk_index = len(chunks) + 1
            chunk_id = stable_chunk_id(source_file, None, chunk_index, piece)
            chunks.append(
                {
                    "chunk_id": chunk_id,
                    "text": piece,
                    "metadata": {
                        "source_file": source_file,
                        "source_reference": source_reference or input_path.as_posix(),
                        "document_title": document_title,
                        "law_name": document_title,
                        "article_number": None,
                        "chapter": current_chapter,
                        "section": current_section,
                        "language": detect_language(piece),
                        "page_range": page_range,
                    },
                    "chunk_index": chunk_index,
                    "part_index": piece_index,
                }
            )

    stats = {
        "source_file": source_file,
        "source_references": sorted(
            {chunk["metadata"]["source_reference"] for chunk in chunks}
        ),
        "document_titles": sorted(
            {chunk["metadata"]["document_title"] for chunk in chunks}
        ),
        "chunk_count": len(chunks),
        "empty_chunks": sum(not chunk["text"].strip() for chunk in chunks),
        "short_chunks": sum(
            len(chunk["text"]) < 20
            and chunk["metadata"].get("article_status") != "repealed"
            for chunk in chunks
        ),
        "repealed_chunks": sum(
            chunk["metadata"].get("article_status") == "repealed" for chunk in chunks
        ),
        "omitted_repealed_chunks": omitted_repealed_chunks,
        "skipped_short_chunks": skipped_short_chunks,
        "duplicate_chunk_ids": len(chunks) - len({chunk["chunk_id"] for chunk in chunks}),
    }
    return chunks, stats


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(
        description="Convert cleaned legal text files into article-level JSONL chunks."
    )
    parser.add_argument("input", type=Path, help="Cleaned UTF-8 text file")
    parser.add_argument(
        "--output",
        type=Path,
        default=PROJECT_ROOT / "chunks",
        help="Output JSONL path (default: chunks/<input stem>.chunks.jsonl)",
    )
    parser.add_argument("--max-chars", type=int, default=2400)
    parser.add_argument("--overlap-chars", type=int, default=240)
    parser.add_argument(
        "--exclude-repealed",
        action="store_true",
        help="Omit repeal-marker-only provisions instead of emitting status chunks",
    )
    args = parser.parse_args()

    if args.max_chars < 200:
        parser.error("--max-chars must be at least 200")
    if args.overlap_chars < 0 or args.overlap_chars >= args.max_chars:
        parser.error("--overlap-chars must be >= 0 and smaller than --max-chars")

    chunks, stats = chunk_file(
        args.input.resolve(),
        max_chars=args.max_chars,
        overlap_chars=args.overlap_chars,
        include_repealed=not args.exclude_repealed,
    )
    output_path = args.output
    if output_path.suffix == "":
        output_path = output_path / f"{args.input.stem}.chunks.jsonl"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="\n") as output_file:
        for chunk in chunks:
            output_file.write(json.dumps(chunk, ensure_ascii=False) + "\n")

    print(json.dumps({"output": str(output_path), **stats}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
