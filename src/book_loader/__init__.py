"""Chapter-oriented ebook loader."""

from .models import Block, Book, Chapter, SourceLocator
from .pipeline import load_book, write_book

__all__ = [
    "Block",
    "Book",
    "Chapter",
    "SourceLocator",
    "load_book",
    "write_book",
]

__version__ = "0.1.0"

