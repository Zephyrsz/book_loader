from __future__ import annotations

import re
import unicodedata
from pathlib import Path

from charset_normalizer import from_bytes

from .models import Block, Book, Chapter, SourceLocator


CHAPTER_PATTERNS = (
    re.compile(r"^\s*(第[零〇一二两三四五六七八九十百千万\d]+[章节回卷部篇集]\s*[^\n]{0,80})\s*$"),
    re.compile(r"^\s*((?:Chapter|CHAPTER)\s+[\dIVXLCDM]+(?:\s*[:：.-]?\s*[^\n]{0,80})?)\s*$"),
    re.compile(r"^\s*((?:序章|楔子|前言|引言|后记|尾声|终章|番外)(?:\s*[:：.-]?\s*[^\n]{0,80})?)\s*$"),
)
MARKDOWN_HEADING = re.compile(r"^(#{1,3})\s+(.+?)\s*$")


def normalize_text(value: str) -> str:
    value = unicodedata.normalize("NFC", value)
    value = value.replace("\u00a0", " ").replace("\u3000", " ")
    value = re.sub(r"[ \t\f\v]+", " ", value)
    return value.strip()


def decode_text(path: Path) -> tuple[str, str]:
    raw = path.read_bytes()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16"), "utf-16"
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig"), "utf-8-sig"
    try:
        return raw.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        result = from_bytes(raw).best()
        if result is None:
            raise ValueError(f"Cannot determine text encoding: {path}")
        return str(result), result.encoding


def heading_title(line: str, markdown: bool = False) -> tuple[str, int | None] | None:
    if markdown:
        match = MARKDOWN_HEADING.match(line)
        if match:
            return normalize_text(match.group(2)), len(match.group(1))
    for pattern in CHAPTER_PATTERNS:
        match = pattern.match(line)
        if match:
            return normalize_text(match.group(1)), None
    return None


def _paragraphs(lines: list[tuple[int, str]], source: str) -> list[Block]:
    blocks: list[Block] = []
    buffer: list[str] = []
    start_line: int | None = None
    end_line: int | None = None

    def flush() -> None:
        nonlocal buffer, start_line, end_line
        text = normalize_text(" ".join(buffer))
        if text:
            blocks.append(
                Block(
                    kind="paragraph",
                    text=text,
                    source_locator=SourceLocator(
                        "text_lines",
                        {"source": source, "line_start": start_line, "line_end": end_line},
                    ),
                )
            )
        buffer = []
        start_line = None
        end_line = None

    for line_no, raw_line in lines:
        line = raw_line.strip()
        if not line:
            flush()
            continue
        if start_line is None:
            start_line = line_no
        end_line = line_no
        buffer.append(line)
    flush()
    return blocks


def parse_text_content(
    content: str,
    source: str,
    title: str,
    *,
    markdown: bool = False,
) -> list[Chapter]:
    lines = content.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    boundaries: list[tuple[int, str, int | None]] = []
    for index, line in enumerate(lines, start=1):
        found = heading_title(line, markdown=markdown)
        if found:
            boundaries.append((index, found[0], found[1]))

    chapters: list[Chapter] = []
    if not boundaries:
        blocks = _paragraphs(list(enumerate(lines, start=1)), source)
        return [
            Chapter(
                title=title,
                blocks=blocks,
                source_locator=SourceLocator(
                    "text_lines", {"source": source, "line_start": 1, "line_end": len(lines)}
                ),
                boundary_basis="single_document",
                boundary_confidence="low",
            )
        ]

    if boundaries[0][0] > 1:
        preface_lines = [(i, lines[i - 1]) for i in range(1, boundaries[0][0])]
        preface = _paragraphs(preface_lines, source)
        if preface:
            chapters.append(
                Chapter(
                    title=title,
                    blocks=preface,
                    source_locator=SourceLocator(
                        "text_lines", {"source": source, "line_start": 1, "line_end": boundaries[0][0] - 1}
                    ),
                    boundary_basis="text_before_first_heading",
                    boundary_confidence="medium",
                    chapter_kind="frontmatter",
                )
            )

    for pos, (line_no, chapter_title, level) in enumerate(boundaries):
        end = boundaries[pos + 1][0] - 1 if pos + 1 < len(boundaries) else len(lines)
        body_lines = [(i, lines[i - 1]) for i in range(line_no + 1, end + 1)]
        blocks = _paragraphs(body_lines, source)
        chapters.append(
            Chapter(
                title=chapter_title,
                blocks=blocks,
                source_locator=SourceLocator(
                    "text_lines", {"source": source, "line_start": line_no, "line_end": end}
                ),
                boundary_basis="markdown_heading" if level else "chapter_heading_regex",
                boundary_confidence="high" if level else "medium",
                chapter_kind="frontmatter" if re.match(r"^(前言|引言|序章|楔子)", chapter_title) else "main",
            )
        )
    return chapters


def load_text(path: Path) -> Book:
    content, encoding = decode_text(path)
    markdown = path.suffix.lower() in {".md", ".markdown"}
    chapters = parse_text_content(content, path.name, path.stem, markdown=markdown)
    return Book(
        source_path=path,
        source_format="markdown" if markdown else "text",
        title=path.stem,
        chapters=chapters,
        metadata={"encoding": encoding},
    )
