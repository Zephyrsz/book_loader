# EPUB Chapter Markdown Design

## Goal

Complete Book Loader's end-to-end EPUB workflow so a user can run one command and receive one standalone Markdown file for each logical chapter. The target acceptance fixture is `经典人物原型45种.epub`.

## Source Structure

The target book is EPUB 2. Its OPF spine contains the cover and 37 HTML documents, while `toc.ncx` declares 35 logical entries targeting `text/part0425.html` through `text/part0459.html`. The cover, image-only copyright page, and in-book table of contents are not logical chapters and must not be exported.

## Chapter Boundaries

- Use OPF spine order as the reading-order authority.
- Use EPUB 3 navigation or EPUB 2 NCX entries as logical chapter boundaries.
- When a table of contents exists, export only content reachable from it by default.
- When several entries target one HTML document, split at their fragment anchors.
- When no navigation exists, fall back to non-empty spine documents and their first heading.
- Use table-of-contents titles as chapter titles, with a source heading as fallback.

For the target book, this produces exactly 35 chapters. The number 45 in the title describes character archetypes, not EPUB chapters.

## Markdown Conversion

Each file contains one H1 chapter title followed by source content in reading order. Headings, paragraphs, lists, block quotes, code blocks, bold text, italic text, links, line breaks, and images are represented with normal Markdown syntax. A source heading identical to the generated H1 is omitted to prevent duplicate titles.

EPUB image resources referenced by exported chapters are copied beneath `assets/`. Chapter files link to those assets using paths relative to the `chapters/` directory. CSS, scripts, navigation markup, and hidden EPUB packaging files are not exported.

## Output

Given an output root, the exporter creates:

```text
<output-root>/经典人物原型45种/
├── assets/
└── chapters/
    ├── C0001.md
    ├── C0002.md
    └── ...
```

The directory name comes from the source filename so it remains stable even when EPUB metadata contains a longer title. Chapter filenames use stable IDs rather than titles, avoiding filesystem punctuation and duplicate-title problems.

Existing output is rejected unless `--force` is provided. Forced replacement removes only this book's output directory, never the entire output root.

## Components

- `epub.py` reads metadata, manifest, spine, navigation, HTML blocks, and image assets.
- `html.py` converts semantic HTML blocks to Markdown-ready content while retaining plain text for indexing.
- `pipeline.py` selects a loader, assigns stable chapter/block coordinates, and invokes export.
- `exporters.py` writes chapter Markdown and referenced assets atomically at the book-directory level.
- `cli.py` validates command arguments, calls the pipeline, and reports the output location.
- `__main__.py` enables `python -m book_loader`.

## Errors

The command fails with a concise message for a missing input, unsupported format, invalid EPUB, unsafe asset path, or existing output without `--force`. Partial conversion output is cleaned up if export fails.

## Verification

Automated tests cover EPUB 2 NCX parsing, navigation-based filtering, Markdown formatting, asset copying, overwrite protection, loader dispatch, and CLI execution. Acceptance verification against the target EPUB requires 35 non-empty files, NCX-aligned titles, valid Chinese text, no HTML/CSS noise, and representative text from early and late chapters.
