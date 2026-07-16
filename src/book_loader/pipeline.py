from __future__ import annotations

import hashlib
from pathlib import Path

from .epub import load_epub
from .html import load_html
from .models import Book
from .text import load_text, normalize_text


def load_book(path: str | Path) -> Book:
    source = Path(path)
    if not source.exists():
        raise FileNotFoundError(source)
    if not source.is_file():
        raise ValueError(f"Book path is not a file: {source}")

    suffix = source.suffix.lower()
    if suffix == ".epub":
        book = load_epub(source)
    elif suffix in {".html", ".htm"}:
        book = load_html(source)
    elif suffix in {".txt", ".md", ".markdown"}:
        book = load_text(source)
    else:
        raise ValueError(f"Unsupported book format: {suffix or '<none>'}")

    block_number = 0
    for reading_order, chapter in enumerate(book.chapters, start=1):
        chapter.chapter_id = f"C{reading_order:04d}"
        chapter.reading_order = reading_order
        char_start = 0
        for block in chapter.blocks:
            block_number += 1
            block.block_id = f"B{block_number:06d}"
            block.char_start = char_start
            block.char_end = char_start + len(block.text)
            normalized_text = normalize_text(block.text)
            block.text_sha256 = hashlib.sha256(normalized_text.encode("utf-8")).hexdigest()
            char_start = block.char_end + 2
    return book


def write_book(book: Book, output: str | Path, force: bool = False) -> Path:
    from .exporters import write_single_markdown

    return write_single_markdown(book, output, force=force)


def convert_epub_to_markdown(
    source: str | Path,
    output: str | Path,
    *,
    force: bool = False,
) -> Path:
    source_path = Path(source)
    if not source_path.exists():
        raise FileNotFoundError(source_path)
    if not source_path.is_file():
        raise ValueError(f"Book path is not a file: {source_path}")
    if source_path.suffix.lower() != ".epub":
        raise ValueError(f"Expected an EPUB file: {source_path}")

    book = load_epub(source_path, navigation_only=False)
    return write_book(book, output, force=force)
