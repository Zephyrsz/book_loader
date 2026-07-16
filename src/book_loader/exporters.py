from __future__ import annotations

import os
import tempfile
from pathlib import Path

from .models import Book


def _plain_markdown(book: Book) -> str:
    parts = [f"# {book.title}"]
    parts.extend(
        block.text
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
    if destination.exists() and not force:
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
        os.replace(temporary, destination)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise
    return destination
