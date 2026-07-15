from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable

from bs4 import BeautifulSoup, Tag

from .models import Block, Book, Chapter, SourceLocator
from .text import normalize_text


BLOCK_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6", "p", "li", "blockquote", "pre"}


def _element_text(element: Tag) -> str:
    for br in element.find_all("br"):
        br.replace_with("\n")
    lines = [normalize_text(line) for line in element.get_text("", strip=False).splitlines()]
    return "\n".join(line for line in lines if line)


def html_blocks(content: bytes | str, source: str) -> list[Block]:
    soup = BeautifulSoup(content, "lxml")
    root = soup.body or soup
    blocks: list[Block] = []
    element_index = 0
    for element in root.find_all(BLOCK_TAGS):
        if any(parent.name in BLOCK_TAGS for parent in element.parents if isinstance(parent, Tag)):
            continue
        text = _element_text(element)
        if not text:
            continue
        element_index += 1
        tag = element.name.lower()
        if tag.startswith("h"):
            kind = "heading"
            level = int(tag[1])
        elif tag == "li":
            kind = "list_item"
            level = None
        elif tag == "blockquote":
            kind = "quote"
            level = None
        elif tag == "pre":
            kind = "code"
            level = None
        else:
            kind = "paragraph"
            level = None
        ancestor_ids = [
            parent.get("id")
            for parent in reversed(list(element.parents))
            if isinstance(parent, Tag) and parent.get("id")
        ]
        if element.get("id"):
            ancestor_ids.append(element.get("id"))
        blocks.append(
            Block(
                kind=kind,
                text=text,
                level=level,
                source_locator=SourceLocator(
                    "html_element",
                    {
                        "source": source,
                        "element_index": element_index,
                        "tag": tag,
                        "anchor_ids": ancestor_ids,
                    },
                ),
            )
        )
    return blocks


def _split_html_blocks(blocks: list[Block], source: str, fallback_title: str) -> list[Chapter]:
    heading_levels = [block.level for block in blocks if block.kind == "heading" and block.level]
    if not heading_levels:
        return [
            Chapter(
                title=fallback_title,
                blocks=blocks,
                source_locator=SourceLocator("html_document", {"source": source}),
                boundary_basis="single_document",
                boundary_confidence="low",
            )
        ]
    split_level = min(heading_levels)
    chapters: list[Chapter] = []
    current_title = fallback_title
    current: list[Block] = []
    before_heading = True
    for block in blocks:
        if block.kind == "heading" and block.level == split_level:
            if current:
                chapters.append(
                    Chapter(
                        title=current_title,
                        blocks=current,
                        source_locator=SourceLocator("html_document", {"source": source}),
                        boundary_basis="html_heading",
                        boundary_confidence="medium",
                        chapter_kind="frontmatter" if before_heading else "main",
                    )
                )
            current_title = block.text
            current = []
            before_heading = False
        else:
            current.append(block)
    if current or not chapters:
        chapters.append(
            Chapter(
                title=current_title,
                blocks=current,
                source_locator=SourceLocator("html_document", {"source": source}),
                boundary_basis="html_heading",
                boundary_confidence="medium",
                chapter_kind="frontmatter" if before_heading else "main",
            )
        )
    return chapters


def load_html(path: Path) -> Book:
    raw = path.read_bytes()
    blocks = html_blocks(raw, path.name)
    soup = BeautifulSoup(raw, "lxml")
    html_title = normalize_text(soup.title.get_text()) if soup.title else path.stem
    return Book(
        source_path=path,
        source_format="html",
        title=html_title,
        chapters=_split_html_blocks(blocks, path.name, html_title),
    )
