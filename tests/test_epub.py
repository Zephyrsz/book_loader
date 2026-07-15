from __future__ import annotations

from collections.abc import Callable

import pytest

from book_loader import load_book
from book_loader.epub import load_epub
from book_loader.html import html_blocks


@pytest.mark.parametrize("loader", [load_book, load_epub])
def test_epub_exports_only_toc_chapters_in_spine_order(
    synthetic_epub,
    loader: Callable,
) -> None:
    book = loader(synthetic_epub.path)

    assert [chapter.title for chapter in book.chapters] == [
        "NCX Chapter One",
        "NCX Chapter Two",
    ]
    assert all("unlisted spine page" not in chapter.plain_text for chapter in book.chapters)


def test_epub_blocks_preserve_markdown_and_indexing_text(synthetic_epub) -> None:
    book = load_epub(synthetic_epub.path)
    first, second = book.chapters[-2:]

    paragraph = next(block for block in first.blocks if block.text.startswith("Read "))
    assert paragraph.text == "Read bold words, quiet words, and the source.\nNext line."
    assert paragraph.markdown == (
        "Read **bold words**, *quiet words*, and "
        "[the source](https://example.com/read?q=1#part).  \nNext line."
    )

    list_items = [block for block in first.blocks if block.kind == "list_item"]
    assert [block.text for block in list_items] == ["First item", "Second item"]
    assert [block.markdown for block in list_items] == ["- First **item**", "- Second item"]

    image = next(block for block in first.blocks if block.text == "Pixel art")
    assert image.markdown == "![Pixel art](book-asset:images/pixel.gif)"

    heading = next(block for block in second.blocks if block.kind == "heading")
    quote = next(block for block in second.blocks if block.kind == "quote")
    inline_code = next(block for block in second.blocks if block.kind == "paragraph")
    code = next(block for block in second.blocks if block.kind == "code")
    assert heading.markdown == "## Internal Heading"
    assert quote.markdown == "> Remember *this* line."
    assert inline_code.markdown == "Use `print()` carefully."
    assert code.text == "first line\nsecond line"
    assert code.markdown == "```\nfirst line\nsecond line\n```"


@pytest.mark.parametrize(
    "body",
    [
        '<img src="../images/pixel.gif"/>',
        '<p><img src="../images/pixel.gif" alt=""/></p>',
    ],
)
def test_html_blocks_retain_images_without_alt_text(body: str) -> None:
    blocks = html_blocks(f"<html><body>{body}</body></html>", "text/chapter.xhtml")

    assert len(blocks) == 1
    assert blocks[0].text == ""
    assert blocks[0].markdown == "![](book-asset:images/pixel.gif)"


def test_epub_loads_image_assets_by_normalized_safe_path(synthetic_epub) -> None:
    book = load_epub(synthetic_epub.path)

    assert book.assets == {"images/pixel.gif": synthetic_epub.image_bytes}


def test_epub_skips_unsafe_and_missing_image_manifest_items(epub2_factory) -> None:
    epub = epub2_factory(
        name="unsafe-assets.epub",
        extra_manifest="""
        <item id="absolute" href="/absolute.gif" media-type="image/gif"/>
        <item id="traversal" href="../../../outside.gif" media-type="image/gif"/>
        <item id="missing" href="images/missing.gif" media-type="image/gif"/>
        """,
    )

    book = load_epub(epub.path)

    assert book.assets == {"images/pixel.gif": epub.image_bytes}


def test_epub_falls_back_to_nonempty_spine_items_without_usable_toc(epub2_factory) -> None:
    epub = epub2_factory(name="empty-toc.epub", empty_toc=True)

    book = load_epub(epub.path)

    assert [chapter.source_locator.data["href"] for chapter in book.chapters] == [
        "text/title.xhtml",
        "text/chapter-one.xhtml",
        "text/chapter-two.xhtml",
    ]


def test_epub_falls_back_when_toc_targets_no_html_spine_items(epub2_factory) -> None:
    epub = epub2_factory(
        name="out-of-spine-toc.epub",
        toc_entries=(("Missing Chapter", "text/missing.xhtml"),),
    )

    book = load_epub(epub.path)

    assert [chapter.source_locator.data["href"] for chapter in book.chapters] == [
        "text/title.xhtml",
        "text/chapter-one.xhtml",
        "text/chapter-two.xhtml",
    ]


def test_epub_filters_to_valid_spine_targets_when_toc_is_partly_usable(epub2_factory) -> None:
    epub = epub2_factory(
        name="partly-usable-toc.epub",
        toc_entries=(
            ("NCX Chapter One", "text/chapter-one.xhtml"),
            ("Missing Chapter", "text/missing.xhtml"),
        ),
    )

    book = load_epub(epub.path)

    assert [chapter.title for chapter in book.chapters] == ["NCX Chapter One"]
    assert [chapter.source_locator.data["href"] for chapter in book.chapters] == [
        "text/chapter-one.xhtml"
    ]
