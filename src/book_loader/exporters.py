from __future__ import annotations

import os
import re
import tempfile
from pathlib import Path

from .models import Book


ORDERED_LIST = re.compile(r"^( {0,3}\d{1,9})([.)])(?=\s)")
BLOCK_MARKER = re.compile(
    r"^( {0,3})(?=(?:#{1,6}(?:\s|$)|>|[-+*](?=\s)|`{3,}|~{3,}|<|={3,}\s*$|-{3,}\s*$))"
)


def _escape_markdown_blocks(text: str) -> str:
    escaped: list[str] = []
    for line in text.split("\n"):
        ordered = ORDERED_LIST.match(line)
        if ordered:
            position = ordered.end(1)
            line = f"{line[:position]}\\{line[position:]}"
        else:
            marker = BLOCK_MARKER.match(line)
            if marker:
                position = marker.end(1)
                line = f"{line[:position]}\\{line[position:]}"
        escaped.append(line)
    return "\n".join(escaped)


def _plain_markdown(book: Book) -> str:
    parts = [f"# {book.title}"]
    parts.extend(
        _escape_markdown_blocks(block.text)
        for chapter in book.chapters
        for block in chapter.blocks
        if block.text
    )
    return "\n\n".join(parts).rstrip() + "\n"


def write_single_markdown(
    book: Book,
    output: str | Path,
    *,
    force: bool = False,
) -> Path:
    destination = Path(output)
    if os.path.lexists(destination) and not force:
        raise FileExistsError(f"Output already exists: {destination}")
    if destination.exists() and not destination.is_file():
        raise ValueError(f"Output path is not a file: {destination}")

    destination.parent.mkdir(parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        newline="\n",
        dir=destination.parent,
        prefix=f".{destination.name}.",
        suffix=".tmp",
        delete=False,
    )
    temporary = Path(handle.name)
    try:
        with handle:
            handle.write(_plain_markdown(book))
        if force:
            os.replace(temporary, destination)
        else:
            try:
                os.link(temporary, destination)
            except FileExistsError as exc:
                raise FileExistsError(f"Output already exists: {destination}") from exc
            temporary.unlink()
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise
    return destination
