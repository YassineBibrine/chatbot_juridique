"""Rebuild an assigned text-cleaning file from its referenced source extracts.

The assignment's source headers identify a document and inclusive page range.
This script compares each assigned page with that source page, records the
comparison in a CSV, and writes the source-extracted page text to a separate
cleaned file. It does not infer, correct, or paraphrase legal wording.

Example:
    python scripts/clean_assignment_from_sources.py \
        "extracted_text/official_gazette/cleaning_assignments_all/member_4.txt"
"""

import argparse
import csv
import re
from pathlib import Path

try:
    from .clean_text import clean_line, review_reasons
except ImportError:
    from clean_text import clean_line, review_reasons


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_HEADER = re.compile(
    r"^--- Source: (.+?) \| Pages (\d+)-(\d+) ---[ \t]*$", re.MULTILINE
)
PAGE_MARKER = re.compile(r"^===== Page (\d+) =====[ \t]*$", re.MULTILINE)


def parse_pages(text: str, description: str) -> dict[int, str]:
    """Return page-number to page-body mappings from a page-marked text file."""
    markers = list(PAGE_MARKER.finditer(text))
    if not markers:
        raise ValueError(f"No page markers found in {description}")

    pages = {}
    for index, marker in enumerate(markers):
        page_number = int(marker.group(1))
        if page_number in pages:
            raise ValueError(
                f"Duplicate page marker {page_number} in {description}"
            )
        end = markers[index + 1].start() if index + 1 < len(markers) else len(text)
        pages[page_number] = text[marker.end() : end].strip("\r\n")
    return pages


def source_path(root: Path, header_path: str) -> Path:
    """Resolve a header path under the project root and reject path traversal."""
    relative_path = Path(*header_path.replace("\\", "/").split("/"))
    resolved = (root / relative_path).resolve()
    try:
        resolved.relative_to(root)
    except ValueError as error:
        raise ValueError(f"Source path escapes project root: {header_path}") from error
    if not resolved.is_file():
        raise FileNotFoundError(f"Referenced source file not found: {resolved}")
    return resolved


def whitespace_folded(text: str) -> str:
    """Fold layout whitespace for a comparison that ignores line wrapping."""
    return " ".join(text.split())


def clean_page_body(text: str) -> str:
    """Normalize each line while preserving page and paragraph line breaks."""
    return "\n".join(clean_line(line) for line in text.splitlines()).strip()


def rebuild(
    assignment_text: str, root: Path
) -> tuple[str, list[dict[str, object]]]:
    """Replace each assignment page body with its corresponding source body."""
    headers = list(SOURCE_HEADER.finditer(assignment_text))
    if not headers:
        raise ValueError("No source sections found in the assignment")

    output_parts = [assignment_text[: headers[0].start()].rstrip()]
    comparisons = []

    for index, header in enumerate(headers):
        section_end = (
            headers[index + 1].start()
            if index + 1 < len(headers)
            else len(assignment_text)
        )
        section_text = assignment_text[header.end() : section_end]
        assigned_pages = parse_pages(section_text, "assignment section")
        first_page, last_page = int(header.group(2)), int(header.group(3))
        expected_pages = list(range(first_page, last_page + 1))
        if sorted(assigned_pages) != expected_pages:
            raise ValueError(
                f"Assignment section {header.group(1)} must contain pages "
                f"{first_page}-{last_page} exactly once"
            )

        original_path = source_path(root, header.group(1))
        original_text = original_path.read_text(encoding="utf-8-sig")
        original_pages = parse_pages(original_text, str(original_path))
        missing_pages = [page for page in expected_pages if page not in original_pages]
        if missing_pages:
            raise ValueError(
                f"{original_path} is missing referenced pages: {missing_pages}"
            )

        rebuilt_pages = []
        for page_number in expected_pages:
            assigned_body = assigned_pages[page_number].strip()
            source_body = original_pages[page_number].strip()
            cleaned_body = clean_page_body(source_body)
            comparisons.append(
                {
                    "source_file": header.group(1),
                    "page": page_number,
                    "exact_match": assigned_body == source_body,
                    "whitespace_folded_match": whitespace_folded(assigned_body)
                    == whitespace_folded(source_body),
                    "assignment_characters": len(assigned_body),
                    "source_characters": len(source_body),
                }
            )
            rebuilt_pages.append(
                f"===== Page {page_number} =====\n{cleaned_body}"
            )

        output_parts.append(
            f"{header.group(0)}\n" + "\n\n".join(rebuilt_pages)
        )

    return "\n\n".join(output_parts).rstrip() + "\n", comparisons


def write_comparison_report(
    report_path: Path, comparisons: list[dict[str, object]]
) -> None:
    """Write one comparison row for every page in the assignment."""
    report_path.parent.mkdir(parents=True, exist_ok=True)
    fields = (
        "source_file",
        "page",
        "exact_match",
        "whitespace_folded_match",
        "assignment_characters",
        "source_characters",
    )
    with report_path.open("w", encoding="utf-8", newline="") as report_file:
        writer = csv.DictWriter(report_file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(comparisons)


def write_review_report(report_path: Path, cleaned_text: str) -> int:
    """Report likely OCR/layout issues without changing uncertain wording."""
    report_path.parent.mkdir(parents=True, exist_ok=True)
    flagged_count = 0
    with report_path.open("w", encoding="utf-8", newline="") as report_file:
        writer = csv.writer(report_file)
        writer.writerow(("line_number", "review_reason", "text"))
        for line_number, line in enumerate(cleaned_text.splitlines(), start=1):
            reasons = review_reasons(line)
            if reasons:
                writer.writerow((line_number, ";".join(reasons), line))
                flagged_count += 1
    return flagged_count


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Compare assigned pages with referenced source text and rebuild "
            "a cleaned copy directly from those sources."
        )
    )
    parser.add_argument("input", type=Path, help="Page-marked assignment text")
    parser.add_argument(
        "--output",
        type=Path,
        help="Cleaned output path (default: <input>.cleaned.txt)",
    )
    parser.add_argument(
        "--report",
        type=Path,
        help="Page comparison CSV (default: <input>.source_comparison.csv)",
    )
    parser.add_argument(
        "--review-report",
        type=Path,
        help="Likely OCR issue CSV (default: <input>.review.csv)",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=PROJECT_ROOT,
        help="Project root used to resolve source headers",
    )
    args = parser.parse_args()

    input_path = args.input.resolve()
    output_path = (
        args.output.resolve()
        if args.output
        else input_path.with_name(f"{input_path.stem}.cleaned{input_path.suffix}")
    )
    report_path = (
        args.report.resolve()
        if args.report
        else input_path.with_name(f"{input_path.stem}.source_comparison.csv")
    )
    review_report_path = (
        args.review_report.resolve()
        if args.review_report
        else input_path.with_name(f"{input_path.stem}.review.csv")
    )
    if len({input_path, output_path, report_path, review_report_path}) != 4:
        parser.error("input, output, and both reports must be different files")

    root = args.root.resolve()
    assignment_text = input_path.read_text(encoding="utf-8-sig")
    cleaned_text, comparisons = rebuild(assignment_text, root)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(cleaned_text, encoding="utf-8")
    write_comparison_report(report_path, comparisons)
    flagged_count = write_review_report(review_report_path, cleaned_text)

    exact_matches = sum(bool(row["exact_match"]) for row in comparisons)
    folded_matches = sum(bool(row["whitespace_folded_match"]) for row in comparisons)
    print(f"Cleaned text: {output_path}")
    print(f"Page comparison report: {report_path}")
    print(f"Likely OCR review report: {review_report_path} ({flagged_count} lines flagged)")
    print(
        f"Compared {len(comparisons)} pages: {exact_matches} exact matches, "
        f"{folded_matches} whitespace-folded matches."
    )


if __name__ == "__main__":
    main()
