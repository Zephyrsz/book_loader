from __future__ import annotations

import warnings
from pathlib import Path

import pytest
from bs4 import XMLParsedAsHTMLWarning

from book_loader.cli import main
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


def test_convert_epub_falls_back_to_visible_text_for_non_block_html(epub2_factory, tmp_path) -> None:
    epub = epub2_factory(
        title_body=(
            '<div class="toc-title">Visible Contents</div>'
            '<div class="toc-entry"><a href="chapter-one.xhtml">Visible Chapter Link</a></div>'
        )
    )
    output = tmp_path / "book.md"

    convert_epub_to_markdown(epub.path, output)

    content = output.read_text(encoding="utf-8")
    assert "Visible Contents" in content
    assert "Visible Chapter Link" in content
    assert "Navigation" not in content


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
