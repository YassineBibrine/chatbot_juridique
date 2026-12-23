"""Safely normalize extracted text and flag likely OCR problems for review.

The script deliberately does not guess or rewrite legal wording.
"""

import argparse
import csv
import re
import unicodedata
from pathlib import Path


HORIZONTAL_SPACE = re.compile(r"[ \t\u00a0\u2000-\u200a\u202f\u205f\u3000]+")
SINGLE_ARABIC_LETTER = re.compile(r"(?<!\S)[\u0621-\u064a](?!\S)")
REPEATED_DOTS = re.compile(r"\.{5,}")


def clean_line(line: str) -> str:
    """Apply whitespace and Unicode cleanup without changing words."""
    line = unicodedata.normalize("NFC", line).replace("\u0640", "")
    line = "".join(
        char
        for char in line
        if char in "\t" or unicodedata.category(char)[0] != "C"
    )
    return HORIZONTAL_SPACE.sub(" ", line).strip()


def review_reasons(line: str) -> list[str]:
    """Return conservative indicators of OCR text that merits a human look."""
    reasons = []
    if "�" in line or "?" in line:
        reasons.append("replacement_or_question_mark")
    if len(SINGLE_ARABIC_LETTER.findall(line)) >= 4:
        reasons.append("many_isolated_arabic_letters")
    if REPEATED_DOTS.search(line):
        reasons.append("long_dot_leader")
    return reasons


def clean_file(input_path: Path, output_path: Path, report_path: Path) -> int:
    original_lines = input_path.read_text(encoding="utf-8-sig").splitlines()
    cleaned_lines = [clean_line(line) for line in original_lines]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(cleaned_lines) + "\n", encoding="utf-8")

    report_path.parent.mkdir(parents=True, exist_ok=True)
    flagged_count = 0
    with report_path.open("w", encoding="utf-8", newline="") as report_file:
        writer = csv.writer(report_file)
        writer.writerow(("line_number", "review_reason", "text"))
        for line_number, line in enumerate(cleaned_lines, start=1):
            reasons = review_reasons(line)
            if reasons:
                writer.writerow((line_number, ";".join(reasons), line))
                flagged_count += 1
    return flagged_count


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Normalize extracted text formatting and report likely OCR issues. "
            "Legal wording is never automatically corrected."
        )
    )
    parser.add_argument("input", type=Path, help="UTF-8 text file to clean")
    parser.add_argument(
        "--output",
        type=Path,
        help="cleaned output path (default: <input>.cleaned.txt)",
    )
    parser.add_argument(
        "--report",
        type=Path,
        help="CSV review report path (default: <input>.review.csv)",
    )
    args = parser.parse_args()

    input_path = args.input
    output_path = args.output or input_path.with_name(
        f"{input_path.stem}.cleaned{input_path.suffix}"
    )
    report_path = args.report or input_path.with_name(
        f"{input_path.stem}.review.csv"
    )
    resolved_paths = {
        input_path.resolve(),
        output_path.resolve(),
        report_path.resolve(),
    }
    if len(resolved_paths) != 3:
        parser.error("input, output, and report must be different files")

    flagged_count = clean_file(input_path, output_path, report_path)
    print(f"Cleaned text: {output_path}")
    print(f"Review report: {report_path} ({flagged_count} lines flagged)")


if __name__ == "__main__":
    main()
