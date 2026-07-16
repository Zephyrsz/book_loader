from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

from .pipeline import convert_epub_to_markdown


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="book-loader",
        description="Extract all EPUB text into one Markdown file.",
    )
    parser.add_argument("input", type=Path, help="EPUB file to convert")
    parser.add_argument("--output", type=Path, help="destination Markdown file")
    parser.add_argument("--force", action="store_true", help="replace an existing output file")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    output = args.output or Path("output") / f"{args.input.stem}.md"
    try:
        result = convert_epub_to_markdown(args.input, output, force=args.force)
    except Exception as exc:
        print(f"book-loader: {exc}", file=sys.stderr)
        return 1
    print(f"Wrote single Markdown file: {result}")
    return 0
