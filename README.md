# Book Loader

Book Loader extracts the visible text from every HTML/XHTML document in an EPUB spine and writes it to one UTF-8 Markdown file.

## Install

```bash
python -m pip install -e .
```

## Convert an EPUB

```bash
python -m book_loader "/path/to/book.epub"
```

The default output is `output/<source-file-name>.md`.

Use an explicit destination or replace an existing file with:

```bash
python -m book_loader "/path/to/book.epub" \
  --output "/path/to/book.md" \
  --force
```

The simplified exporter preserves text in EPUB spine order. It does not export images, per-chapter files, JSON indexes, or CSS/HTML markup.

## Test

```bash
PYTHONPATH=src python -m pytest
```
