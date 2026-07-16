from __future__ import annotations

import posixpath
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

from bs4 import BeautifulSoup, Comment, NavigableString, Tag

from .models import Block, Book, Chapter, SourceLocator
from .text import normalize_text


BLOCK_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6", "p", "li", "blockquote", "pre", "img"}
VISIBLE_BLOCK_TAGS = {
    "address",
    "article",
    "aside",
    "blockquote",
    "dd",
    "div",
    "dl",
    "dt",
    "figcaption",
    "figure",
    "footer",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "header",
    "li",
    "main",
    "nav",
    "ol",
    "p",
    "pre",
    "section",
    "table",
    "td",
    "th",
    "tr",
    "ul",
}


def _html_soup(content: bytes | str) -> BeautifulSoup:
    prefix = content.lstrip()[:100]
    xml_declaration = b"<?xml" if isinstance(prefix, bytes) else "<?xml"
    parser = "xml" if prefix.startswith(xml_declaration) else "lxml"
    return BeautifulSoup(content, parser)


def html_visible_text(content: bytes | str) -> str:
    soup = _html_soup(content)
    root = soup.body or soup
    for element in root.find_all(["img", "script", "style", "noscript", "template"]):
        element.decompose()
    for element in root.find_all(attrs={"hidden": True}):
        element.decompose()
    for comment in root.find_all(string=lambda value: isinstance(value, Comment)):
        comment.extract()

    def render(node: object) -> str:
        if isinstance(node, NavigableString):
            return re.sub(r"\s+", " ", str(node))
        if not isinstance(node, Tag):
            return ""
        tag = node.name.lower()
        if tag == "br":
            return "\n"
        if tag == "pre":
            inner = node.get_text("", strip=False).replace("\r\n", "\n").replace("\r", "\n")
        else:
            inner = "".join(render(child) for child in node.children)
        if tag in VISIBLE_BLOCK_TAGS:
            return f"\n\n{inner}\n\n"
        return inner

    lines: list[str] = []
    for raw_line in render(root).split("\n"):
        line = normalize_text(raw_line)
        if line:
            lines.append(line)
        elif lines and lines[-1]:
            lines.append("")
    while lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines)


def _normalize_rendered(value: str, *, preserve_hard_breaks: bool = False) -> str:
    lines: list[str] = []
    for raw_line in value.split("\n"):
        hard_break = preserve_hard_breaks and raw_line.endswith("  ")
        line = normalize_text(raw_line)
        lines.append(f"{line}  " if line and hard_break else line)
    while lines and not lines[0]:
        lines.pop(0)
    while lines and not lines[-1]:
        lines.pop()
    normalized: list[str] = []
    for line in lines:
        if line or not normalized or normalized[-1]:
            normalized.append(line)
    return "\n".join(normalized)


def _image_target(src: str, source: str) -> str:
    parsed = urlsplit(src)
    if parsed.scheme or parsed.netloc:
        return src
    path = unquote(parsed.path)
    if not path or posixpath.isabs(path):
        return path
    resolved = posixpath.normpath(posixpath.join(posixpath.dirname(source), path))
    if resolved == ".." or resolved.startswith("../"):
        return path
    return f"book-asset:{resolved}"


def _render_node(node: object, source: str, *, markdown: bool) -> str:
    if isinstance(node, NavigableString):
        return re.sub(r"\s+", " ", str(node))
    if not isinstance(node, Tag):
        return ""

    tag = node.name.lower()
    if tag == "br":
        return "  \n" if markdown else "\n"
    if tag == "img":
        alt = normalize_text(node.get("alt", ""))
        if not markdown:
            return alt
        src = normalize_text(node.get("src", ""))
        if not src:
            return alt
        return f"![{alt}]({_image_target(src, source)})"

    rendered = "".join(_render_node(child, source, markdown=markdown) for child in node.children)
    if not markdown:
        return rendered

    inner = _normalize_rendered(rendered, preserve_hard_breaks=True)
    if not inner:
        return ""
    if tag in {"strong", "b"}:
        return f"**{inner}**"
    if tag in {"em", "i"}:
        return f"*{inner}*"
    if tag == "a":
        href = normalize_text(node.get("href", ""))
        return f"[{inner}]({href})" if href else inner
    if tag == "code" and node.parent and node.parent.name != "pre":
        delimiter = "``" if "`" in inner else "`"
        return f"{delimiter}{inner}{delimiter}"
    return rendered


def _element_text(element: Tag, source: str) -> str:
    if element.name.lower() == "pre":
        code = element.get_text("", strip=False).replace("\r\n", "\n").replace("\r", "\n")
        return _normalize_rendered(code)
    return _normalize_rendered(_render_node(element, source, markdown=False))


def _element_markdown(element: Tag, source: str) -> str:
    tag = element.name.lower()
    if tag == "pre":
        code = element.get_text("", strip=False).replace("\r\n", "\n").replace("\r", "\n").strip("\n")
        return f"```\n{code}\n```" if code else ""
    if tag == "img":
        return _render_node(element, source, markdown=True)

    content = _normalize_rendered(
        "".join(_render_node(child, source, markdown=True) for child in element.children),
        preserve_hard_breaks=True,
    )
    if not content:
        return ""
    if tag.startswith("h"):
        return f"{'#' * int(tag[1])} {content}"
    if tag == "li":
        marker = "1." if element.parent and element.parent.name == "ol" else "-"
        return f"{marker} {content}"
    if tag == "blockquote":
        return "\n".join(f"> {line}" if line else ">" for line in content.splitlines())
    return content


def html_blocks(
    content: bytes | str,
    source: str,
    *,
    include_images: bool = True,
) -> list[Block]:
    soup = _html_soup(content)
    root = soup.body or soup
    if not include_images:
        for image in root.find_all("img"):
            image.decompose()
    blocks: list[Block] = []
    element_index = 0
    for element in root.find_all(BLOCK_TAGS):
        if any(parent.name in BLOCK_TAGS for parent in element.parents if isinstance(parent, Tag)):
            continue
        text = _element_text(element, source)
        markdown = _element_markdown(element, source)
        if not text and not markdown:
            continue
        element_index += 1
        tag = element.name.lower()
        if tag.startswith("h"):
            kind = "heading"
            level = int(tag[1])
        elif tag == "li":
            kind = "list_item"
            level = None
        elif tag == "blockquote":
            kind = "quote"
            level = None
        elif tag == "pre":
            kind = "code"
            level = None
        else:
            kind = "paragraph"
            level = None
        ancestor_ids = [
            parent.get("id")
            for parent in reversed(list(element.parents))
            if isinstance(parent, Tag) and parent.get("id")
        ]
        if element.get("id"):
            ancestor_ids.append(element.get("id"))
        blocks.append(
            Block(
                kind=kind,
                text=text,
                level=level,
                markdown=markdown or None,
                source_locator=SourceLocator(
                    "html_element",
                    {
                        "source": source,
                        "element_index": element_index,
                        "tag": tag,
                        "anchor_ids": ancestor_ids,
                    },
                ),
            )
        )
    return blocks


def _split_html_blocks(blocks: list[Block], source: str, fallback_title: str) -> list[Chapter]:
    heading_levels = [block.level for block in blocks if block.kind == "heading" and block.level]
    if not heading_levels:
        return [
            Chapter(
                title=fallback_title,
                blocks=blocks,
                source_locator=SourceLocator("html_document", {"source": source}),
                boundary_basis="single_document",
                boundary_confidence="low",
            )
        ]
    split_level = min(heading_levels)
    chapters: list[Chapter] = []
    current_title = fallback_title
    current: list[Block] = []
    before_heading = True
    for block in blocks:
        if block.kind == "heading" and block.level == split_level:
            if current:
                chapters.append(
                    Chapter(
                        title=current_title,
                        blocks=current,
                        source_locator=SourceLocator("html_document", {"source": source}),
                        boundary_basis="html_heading",
                        boundary_confidence="medium",
                        chapter_kind="frontmatter" if before_heading else "main",
                    )
                )
            current_title = block.text
            current = []
            before_heading = False
        else:
            current.append(block)
    if current or not chapters:
        chapters.append(
            Chapter(
                title=current_title,
                blocks=current,
                source_locator=SourceLocator("html_document", {"source": source}),
                boundary_basis="html_heading",
                boundary_confidence="medium",
                chapter_kind="frontmatter" if before_heading else "main",
            )
        )
    return chapters


def load_html(path: Path) -> Book:
    raw = path.read_bytes()
    blocks = html_blocks(raw, path.name)
    soup = BeautifulSoup(raw, "lxml")
    html_title = normalize_text(soup.title.get_text()) if soup.title else path.stem
    return Book(
        source_path=path,
        source_format="html",
        title=html_title,
        chapters=_split_html_blocks(blocks, path.name, html_title),
    )
