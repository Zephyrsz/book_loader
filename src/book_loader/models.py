from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal


BlockKind = Literal["heading", "paragraph", "list_item", "quote", "code"]


@dataclass(slots=True)
class SourceLocator:
    kind: str
    data: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {"kind": self.kind, **self.data}


@dataclass(slots=True)
class Block:
    kind: BlockKind
    text: str
    source_locator: SourceLocator
    level: int | None = None
    block_id: str | None = None
    char_start: int | None = None
    char_end: int | None = None
    text_sha256: str | None = None
    markdown: str | None = None

    def to_dict(self, chapter_id: str) -> dict[str, Any]:
        data = asdict(self)
        data["chapter_id"] = chapter_id
        data["source_locator"] = self.source_locator.to_dict()
        return data


@dataclass(slots=True)
class Chapter:
    title: str
    blocks: list[Block]
    source_locator: SourceLocator
    boundary_basis: str
    boundary_confidence: Literal["high", "medium", "low"]
    chapter_kind: str = "main"
    chapter_id: str | None = None
    reading_order: int | None = None

    @property
    def plain_text(self) -> str:
        return "\n\n".join(block.text for block in self.blocks)


@dataclass(slots=True)
class Book:
    source_path: Path
    source_format: str
    title: str
    authors: list[str] = field(default_factory=list)
    language: str | None = None
    chapters: list[Chapter] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    assets: dict[str, bytes] = field(default_factory=dict)
