from __future__ import annotations

import hashlib
import unicodedata

import pytest

from book_loader import load_book


def _sha256(text: str) -> str:
    normalized = unicodedata.normalize("NFC", text)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def test_load_markdown_assigns_stable_ids_offsets_and_hashes(tmp_path) -> None:
    path = tmp_path / "story.md"
    path.write_text(
        "# Chapter One\n\n"
        "Hello, 世界。\n\n"
        "Cafe\u0301 society.\n\n"
        "# Chapter Two\n\n"
        "The end.\n",
        encoding="utf-8",
    )

    book = load_book(path)

    assert [chapter.chapter_id for chapter in book.chapters] == ["C0001", "C0002"]
    assert [chapter.reading_order for chapter in book.chapters] == [1, 2]

    first, second = book.chapters
    assert [block.block_id for block in first.blocks] == ["B000001", "B000002"]
    assert [block.block_id for block in second.blocks] == ["B000003"]

    assert first.plain_text == "Hello, 世界。\n\nCafé society."
    assert [(block.char_start, block.char_end) for block in first.blocks] == [
        (0, len("Hello, 世界。")),
        (len("Hello, 世界。\n\n"), len(first.plain_text)),
    ]
    assert [(block.char_start, block.char_end) for block in second.blocks] == [
        (0, len("The end.")),
    ]
    assert [block.text_sha256 for block in first.blocks] == [
        _sha256("Hello, 世界。"),
        _sha256("Café society."),
    ]
    assert second.blocks[0].text_sha256 == _sha256("The end.")


def test_load_book_rejects_missing_path(tmp_path) -> None:
    with pytest.raises(FileNotFoundError):
        load_book(tmp_path / "missing.md")


def test_load_book_rejects_directory(tmp_path) -> None:
    with pytest.raises(ValueError, match="not a file"):
        load_book(tmp_path)


def test_load_book_rejects_unsupported_suffix(tmp_path) -> None:
    path = tmp_path / "story.pdf"
    path.write_bytes(b"not a PDF")

    with pytest.raises(ValueError, match="Unsupported book format"):
        load_book(path)
