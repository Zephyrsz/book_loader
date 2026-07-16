from __future__ import annotations

import warnings
from pathlib import Path

import pytest
from bs4 import XMLParsedAsHTMLWarning

from book_loader.cli import main
from book_loader.epub import load_epub
from book_loader.html import html_visible_text
from book_loader.pipeline import convert_epub_to_markdown


def test_convert_epub_writes_all_spine_text_to_one_markdown_file(synthetic_epub, tmp_path) -> None:
    output = tmp_path / "book.md"

    with warnings.catch_warnings():
        warnings.simplefilter("error", XMLParsedAsHTMLWarning)
        result = convert_epub_to_markdown(synthetic_epub.path, output)

    assert result == output
    assert output.is_file()
    content = output.read_text(encoding="utf-8")
    assert content.startswith("# Synthetic EPUB\n\n")
    assert "Contents" in content
    assert "This unlisted spine page must not be exported." in content
    assert "Read bold words, quiet words, and the source.\nNext line." in content
    assert "First item" in content
    assert "Internal Heading" in content
    assert content.index("Contents") < content.index("Document Heading One")
    assert content.index("Document Heading One") < content.index("Internal Heading")
    assert "<html" not in content
    assert "book-asset:" not in content
    assert "![" not in content
    assert "Pixel art" not in content
    assert set(tmp_path.iterdir()) == {synthetic_epub.path, output}


def test_convert_epub_requires_force_to_replace_output(synthetic_epub, tmp_path) -> None:
    output = tmp_path / "book.md"
    output.write_text("existing", encoding="utf-8")

    with pytest.raises(FileExistsError, match="already exists"):
        convert_epub_to_markdown(synthetic_epub.path, output)

    convert_epub_to_markdown(synthetic_epub.path, output, force=True)

    assert output.read_text(encoding="utf-8").startswith("# Synthetic EPUB")


def test_convert_epub_does_not_replace_broken_symlink_without_force(
    synthetic_epub,
    tmp_path,
) -> None:
    output = tmp_path / "book.md"
    output.symlink_to(tmp_path / "missing-target.md")

    with pytest.raises(FileExistsError, match="already exists"):
        convert_epub_to_markdown(synthetic_epub.path, output)

    assert output.is_symlink()


def test_all_text_mode_does_not_load_image_assets(synthetic_epub) -> None:
    book = load_epub(synthetic_epub.path, navigation_only=False)

    assert book.assets == {}


def test_visible_text_omits_comments_templates_and_hidden_elements() -> None:
    content = """
    <html><body>
      before<!-- hidden comment -->
      <template>template noise</template>
      <p hidden>hidden text</p>
      <p>shown</p>
    </body></html>
    """

    text = html_visible_text(content)

    assert "before" in text
    assert "shown" in text
    assert "hidden comment" not in text
    assert "template noise" not in text
    assert "hidden text" not in text


def test_all_text_mode_does_not_require_valid_navigation(epub2_factory) -> None:
    epub = epub2_factory(name="malformed-toc.epub", malformed_toc=True)

    book = load_epub(epub.path, navigation_only=False)

    text = "\n".join(chapter.plain_text for chapter in book.chapters)
    assert "Document Heading One" in text


def test_convert_epub_extracts_all_visible_text_from_mixed_html(epub2_factory, tmp_path) -> None:
    epub = epub2_factory(
        title_body=(
            '<div class="toc-title">Visible Before</div>'
            '<p>Visible Middle</p>'
            '<a href="chapter-one.xhtml">Visible After</a>'
        )
    )
    output = tmp_path / "book.md"

    convert_epub_to_markdown(epub.path, output)

    content = output.read_text(encoding="utf-8")
    assert "Visible Before" in content
    assert "Visible Middle" in content
    assert "Visible After" in content
    assert content.index("Visible Before") < content.index("Visible Middle")
    assert content.index("Visible Middle") < content.index("Visible After")
    assert "Navigation" not in content


def test_convert_epub_escapes_markdown_block_markers_in_body(epub2_factory, tmp_path) -> None:
    epub = epub2_factory(
        title_body=(
            "<div># Body Heading</div>"
            "<div>- List-looking text</div>"
            "<div>&gt; Quote-looking text</div>"
            "<div>1. Ordered-looking text</div>"
            "<div>``` Fence-looking text</div>"
            "<div>&lt;aside&gt;HTML-looking text&lt;/aside&gt;</div>"
            "<div>Setext Body Heading<br/>=</div>"
            "<div>Another Setext Heading<br/>==</div>"
        )
    )
    output = tmp_path / "book.md"

    convert_epub_to_markdown(epub.path, output)

    content = output.read_text(encoding="utf-8")
    assert [line for line in content.splitlines() if line.startswith("# ")] == [
        "# Synthetic EPUB"
    ]
    assert "\\# Body Heading" in content
    assert "\\- List-looking text" in content
    assert "\\> Quote-looking text" in content
    assert "1\\. Ordered-looking text" in content
    assert "\\``` Fence-looking text" in content
    assert "\\<aside>HTML-looking text</aside>" in content
    assert "Setext Body Heading\n\\=" in content
    assert "Another Setext Heading\n\\==" in content


def test_cli_converts_epub_to_single_markdown(synthetic_epub, tmp_path, capsys) -> None:
    output = tmp_path / "book.md"

    exit_code = main([str(synthetic_epub.path), "--output", str(output)])

    assert exit_code == 0
    assert output.is_file()
    stdout = capsys.readouterr().out
    assert str(output) in stdout
    assert "single Markdown file" in stdout


def test_cli_reports_conversion_errors(synthetic_epub, tmp_path, capsys) -> None:
    output = tmp_path / "book.md"
    output.write_text("existing", encoding="utf-8")

    exit_code = main([str(synthetic_epub.path), "--output", str(output)])

    assert exit_code == 1
    assert "already exists" in capsys.readouterr().err


def test_cli_default_output_uses_source_stem(synthetic_epub, tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)

    exit_code = main([str(synthetic_epub.path)])

    assert exit_code == 0
    assert (tmp_path / "output" / "synthetic.md").is_file()
