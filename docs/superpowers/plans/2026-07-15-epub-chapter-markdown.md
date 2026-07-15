# EPUB Chapter Markdown Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make Book Loader convert an EPUB into one Markdown file per logical navigation chapter and use it to export all 35 chapters of `经典人物原型45种.epub`.

**Architecture:** Keep format parsing in the existing loaders, add a small pipeline for dispatch and stable IDs, and add a filesystem exporter behind a CLI. EPUB navigation remains the chapter-boundary authority while the spine remains the ordering authority; HTML blocks carry both normalized text and Markdown-ready content.

**Tech Stack:** Python 3.11+, argparse, zipfile, ElementTree, BeautifulSoup/lxml, pytest

---

### Task 1: Restore the package pipeline

**Files:**
- Create: `tests/test_pipeline.py`
- Create: `src/book_loader/pipeline.py`

- [ ] Write a failing test that loads a temporary Markdown book and asserts chapter IDs, block IDs, and character offsets.
- [ ] Run `PYTHONPATH=src /Users/rgwei/anaconda3/bin/python3.13 -m pytest tests/test_pipeline.py -v` and confirm failure because `book_loader.pipeline` is missing.
- [ ] Implement `load_book(path)` format dispatch and stable coordinate assignment; define `write_book()` as the exporter boundary.
- [ ] Re-run the focused test and the complete suite.

### Task 2: Preserve EPUB navigation, formatting, and assets

**Files:**
- Create: `tests/conftest.py`
- Create: `tests/test_epub.py`
- Modify: `src/book_loader/models.py`
- Modify: `src/book_loader/html.py`
- Modify: `src/book_loader/epub.py`

- [ ] Build a synthetic EPUB 2 fixture with an unlisted title page, two NCX chapters, inline emphasis, a list, and an image.
- [ ] Write failing assertions that only two navigation chapters load, their order and titles match NCX, Markdown-ready content retains emphasis, and the image resource is captured.
- [ ] Run the focused test and confirm the failures describe missing filtering/format/asset behavior.
- [ ] Add optional Markdown content to blocks and an asset mapping to books.
- [ ] Convert supported HTML semantics to Markdown-ready block content, using an internal asset URI for EPUB images.
- [ ] Filter to navigation-targeted spine items when navigation exists, retain the current fragment split behavior, and load safe image assets.
- [ ] Re-run focused and complete tests.

### Task 3: Export one Markdown file per chapter

**Files:**
- Create: `tests/test_exporters.py`
- Create: `src/book_loader/exporters.py`
- Modify: `src/book_loader/pipeline.py`

- [ ] Write failing tests for stable `C0001.md` paths, one H1 per chapter, Markdown block rendering, copied image links, existing-output rejection, and forced replacement.
- [ ] Run the focused test and confirm failure because the exporter is missing.
- [ ] Implement book-directory staging, chapter rendering, safe asset output, and scoped force replacement.
- [ ] Connect `pipeline.write_book()` to the exporter and return a structured export result.
- [ ] Re-run focused and complete tests.

### Task 4: Add the command-line interface and installable package docs

**Files:**
- Create: `tests/test_cli.py`
- Create: `src/book_loader/cli.py`
- Create: `src/book_loader/__main__.py`
- Create: `README.md`

- [ ] Write a failing CLI integration test that converts the synthetic EPUB and reports two chapters.
- [ ] Run the focused test and confirm failure because the CLI module is missing.
- [ ] Implement positional input, `--output`, and `--force`; produce concise errors and a success summary.
- [ ] Add `__main__.py` and root installation/usage documentation required by `pyproject.toml`.
- [ ] Re-run the focused test, complete suite, help command, and editable install without dependency resolution.

### Task 5: Convert and validate the target book

**Files:**
- Generate (gitignored): `output/经典人物原型45种/chapters/C0001.md` through `C0035.md`
- Generate as referenced: `output/经典人物原型45种/assets/`

- [ ] Run the CLI against `/Users/rgwei/pj/pj_novel/当前电子书/经典人物原型45种.epub` with `--force`.
- [ ] Assert there are exactly 35 non-empty chapter files and no unexpected output files.
- [ ] Compare every generated H1 with flattened NCX order.
- [ ] Inspect representative early, middle, and final chapter text for Chinese content and Markdown structure.
- [ ] Scan output for raw HTML, CSS, JavaScript, unresolved `book-asset:` links, and replacement characters.
- [ ] Run the full pytest suite and `git diff --check` as fresh completion evidence.

### Task 6: Integrate the verified branch

**Files:**
- Merge the verified commits from `feature/epub-chapter-markdown` into `main`.

- [ ] Commit implementation and tests after all verification commands pass.
- [ ] Fast-forward `main` to the feature branch without rewriting user history.
- [ ] Re-run the full test suite and real-book output validation from the main worktree.
