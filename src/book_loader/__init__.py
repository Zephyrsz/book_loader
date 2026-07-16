"""Chapter-oriented ebook loader."""

from .models import Block, Book, Chapter, SourceLocator
from .pipeline import convert_epub_to_markdown, load_book, write_book

__all__ = [
    "Block",
    "Book",
    "Chapter",
    "SourceLocator",
    "convert_epub_to_markdown",
    "load_book",
    "write_book",
]

__version__ = "0.1.0"
