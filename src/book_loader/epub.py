from __future__ import annotations

import posixpath
import zipfile
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote, urldefrag, urlsplit
from xml.etree import ElementTree as ET

from bs4 import BeautifulSoup

from .html import html_blocks, html_visible_text
from .models import Block, Book, Chapter, SourceLocator
from .text import normalize_text


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _resolve(base_file: str, href: str) -> str:
    path, _ = urldefrag(href)
    return posixpath.normpath(posixpath.join(posixpath.dirname(base_file), unquote(path)))


def _safe_zip_path(base_file: str, href: str) -> str | None:
    parsed = urlsplit(href)
    if parsed.scheme or parsed.netloc:
        return None
    path = unquote(parsed.path)
    if not path or posixpath.isabs(path):
        return None
    resolved = posixpath.normpath(posixpath.join(posixpath.dirname(base_file), path))
    if resolved in {"", ".", ".."} or resolved.startswith("../"):
        return None
    return resolved


def _fragment(href: str) -> str | None:
    return urldefrag(href)[1] or None


def _child_text(element: ET.Element, local_name: str) -> str | None:
    for child in element.iter():
        if _local_name(child.tag) == local_name and child.text:
            return normalize_text(child.text)
    return None


@dataclass(slots=True)
class TocEntry:
    href: str
    fragment: str | None
    title: str


def _read_toc(zf: zipfile.ZipFile, manifest: dict[str, dict[str, str]], opf_path: str) -> list[TocEntry]:
    toc_item = next((item for item in manifest.values() if "nav" in item.get("properties", "").split()), None)
    if toc_item:
        nav_path = _resolve(opf_path, toc_item["href"])
        soup = BeautifulSoup(zf.read(nav_path), "lxml")
        nav = soup.find("nav", attrs={"epub:type": "toc"}) or soup.find("nav")
        if nav:
            return [
                TocEntry(_resolve(nav_path, anchor["href"]), _fragment(anchor["href"]), normalize_text(anchor.get_text()))
                for anchor in nav.find_all("a", href=True)
                if normalize_text(anchor.get_text())
            ]

    ncx_item = next(
        (item for item in manifest.values() if item.get("media_type") == "application/x-dtbncx+xml"),
        None,
    )
    if not ncx_item:
        return []
    ncx_path = _resolve(opf_path, ncx_item["href"])
    root = ET.fromstring(zf.read(ncx_path))
    entries: list[TocEntry] = []
    for nav_point in root.iter():
        if _local_name(nav_point.tag) != "navPoint":
            continue
        title = _child_text(nav_point, "text")
        content = next((x for x in nav_point.iter() if _local_name(x.tag) == "content"), None)
        if title and content is not None and content.get("src"):
            src = content.get("src", "")
            entries.append(TocEntry(_resolve(ncx_path, src), _fragment(src), title))
    return entries


def _split_spine_item(
    blocks: list[Block],
    href: str,
    toc_entries: list[TocEntry],
) -> list[Chapter]:
    direct = [entry for entry in toc_entries if entry.href == href]
    fallback = next((block.text for block in blocks if block.kind == "heading"), Path(href).stem)
    initial_title = next((entry.title for entry in direct if not entry.fragment), None) or (
        direct[0].title if direct else fallback
    )
    anchor_titles = {entry.fragment: entry.title for entry in direct if entry.fragment}

    if not anchor_titles:
        basis = "epub_toc" if direct else "epub_spine"
        confidence = "high" if direct else "low"
        return [
            Chapter(
                title=initial_title,
                blocks=blocks,
                source_locator=SourceLocator("epub_item", {"href": href}),
                boundary_basis=basis,
                boundary_confidence=confidence,
            )
        ]

    chapters: list[Chapter] = []
    current_title = initial_title
    current: list[Block] = []
    seen_anchor = False
    for block in blocks:
        anchors = block.source_locator.data.get("anchor_ids", [])
        matched = next((anchor for anchor in anchors if anchor in anchor_titles), None)
        if matched and current:
            chapters.append(
                Chapter(
                    title=current_title,
                    blocks=current,
                    source_locator=SourceLocator("epub_item", {"href": href}),
                    boundary_basis="epub_toc_anchor",
                    boundary_confidence="high",
                    chapter_kind="frontmatter" if not seen_anchor else "main",
                )
            )
            current = []
        if matched:
            current_title = anchor_titles[matched]
            seen_anchor = True
        current.append(block)
    if current:
        chapters.append(
            Chapter(
                title=current_title,
                blocks=current,
                source_locator=SourceLocator("epub_item", {"href": href}),
                boundary_basis="epub_toc_anchor",
                boundary_confidence="high",
                chapter_kind="main" if seen_anchor else "frontmatter",
            )
        )
    return chapters


def load_epub(path: Path, *, navigation_only: bool = True) -> Book:
    with zipfile.ZipFile(path) as zf:
        container = ET.fromstring(zf.read("META-INF/container.xml"))
        rootfile = next((node for node in container.iter() if _local_name(node.tag) == "rootfile"), None)
        if rootfile is None or not rootfile.get("full-path"):
            raise ValueError("EPUB container does not declare an OPF package")
        opf_path = rootfile.get("full-path", "")
        opf_root = ET.fromstring(zf.read(opf_path))

        metadata_node = next((x for x in opf_root if _local_name(x.tag) == "metadata"), None)
        metadata: dict[str, list[str]] = {}
        if metadata_node is not None:
            for node in metadata_node:
                text = normalize_text(node.text or "")
                if text:
                    metadata.setdefault(_local_name(node.tag), []).append(text)

        manifest: dict[str, dict[str, str]] = {}
        for node in opf_root.iter():
            if _local_name(node.tag) == "item" and node.get("id") and node.get("href"):
                manifest[node.get("id", "")] = {
                    "href": node.get("href", ""),
                    "media_type": node.get("media-type", ""),
                    "properties": node.get("properties", ""),
                }
        spine = next((x for x in opf_root.iter() if _local_name(x.tag) == "spine"), None)
        idrefs = [
            node.get("idref", "")
            for node in (spine if spine is not None else [])
            if _local_name(node.tag) == "itemref" and node.get("idref")
        ]
        toc = _read_toc(zf, manifest, opf_path) if navigation_only else []
        toc_targets = {entry.href for entry in toc}
        spine_html_hrefs = {
            _resolve(opf_path, item["href"])
            for idref in idrefs
            if (item := manifest.get(idref)) and "html" in item["media_type"]
        }
        usable_toc_targets = toc_targets & spine_html_hrefs if navigation_only else set()
        assets: dict[str, bytes] = {}
        if navigation_only:
            for item in manifest.values():
                if not item.get("media_type", "").startswith("image/"):
                    continue
                asset_path = _safe_zip_path(opf_path, item["href"])
                if asset_path is None:
                    continue
                try:
                    assets[asset_path] = zf.read(asset_path)
                except KeyError:
                    continue

        chapters: list[Chapter] = []
        for idref in idrefs:
            item = manifest.get(idref)
            if not item or "html" not in item["media_type"]:
                continue
            href = _resolve(opf_path, item["href"])
            if usable_toc_targets and href not in usable_toc_targets:
                continue
            content = zf.read(href)
            if navigation_only:
                blocks = html_blocks(content, href)
            else:
                visible_text = html_visible_text(content)
                blocks = (
                    [
                        Block(
                            kind="paragraph",
                            text=visible_text,
                            source_locator=SourceLocator("html_document", {"source": href}),
                        )
                    ]
                    if visible_text
                    else []
                )
            if blocks:
                chapters.extend(_split_spine_item(blocks, href, toc))

    title = metadata.get("title", [path.stem])[0]
    return Book(
        source_path=path,
        source_format="epub",
        title=title,
        authors=metadata.get("creator", []),
        language=metadata.get("language", [None])[0],
        chapters=chapters,
        metadata={"opf_path": opf_path, "toc_entries": len(toc)},
        assets=assets,
    )
