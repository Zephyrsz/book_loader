from __future__ import annotations

import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import pytest


PIXEL_GIF = (
    b"GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!\xf9\x04\x01\x00\x00\x00\x00,"
    b"\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;"
)


@dataclass(frozen=True)
class SyntheticEpub:
    path: Path
    image_bytes: bytes


@pytest.fixture
def epub2_factory(tmp_path: Path) -> Callable[..., SyntheticEpub]:
    def create(
        *,
        name: str = "synthetic.epub",
        extra_manifest: str = "",
        empty_toc: bool = False,
        malformed_toc: bool = False,
        toc_entries: tuple[tuple[str, str], ...] | None = None,
        title_body: str | None = None,
    ) -> SyntheticEpub:
        path = tmp_path / name
        container_xml = """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="content.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>
"""
        content_opf = f"""<?xml version="1.0" encoding="UTF-8"?>
<package version="2.0" unique-identifier="book-id" xmlns="http://www.idpf.org/2007/opf">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:identifier id="book-id">urn:uuid:synthetic-book</dc:identifier>
    <dc:title>Synthetic EPUB</dc:title>
    <dc:creator>Test Author</dc:creator>
    <dc:language>en</dc:language>
  </metadata>
  <manifest>
    <item id="toc" href="toc.ncx" media-type="application/x-dtbncx+xml"/>
    <item id="title" href="text/title.xhtml" media-type="application/xhtml+xml"/>
    <item id="chapter-one" href="text/chapter-one.xhtml" media-type="application/xhtml+xml"/>
    <item id="chapter-two" href="text/chapter-two.xhtml" media-type="application/xhtml+xml"/>
    <item id="pixel" href="images/pixel.gif" media-type="image/gif"/>
    {extra_manifest}
  </manifest>
  <spine toc="toc">
    <itemref idref="title"/>
    <itemref idref="chapter-one"/>
    <itemref idref="chapter-two"/>
  </spine>
</package>
"""
        default_toc_entries = (
            ("NCX Chapter One", "text/chapter-one.xhtml"),
            ("NCX Chapter Two", "text/chapter-two.xhtml"),
        )
        selected_toc_entries = () if empty_toc else (toc_entries or default_toc_entries)
        nav_points = "\n".join(
            f"""    <navPoint id="entry-{index}" playOrder="{index}">
      <navLabel><text>{title}</text></navLabel>
      <content src="{href}"/>
    </navPoint>"""
            for index, (title, href) in enumerate(selected_toc_entries, start=1)
        )
        toc_ncx = f"""<?xml version="1.0" encoding="UTF-8"?>
<ncx version="2005-1" xmlns="http://www.daisy.org/z3986/2005/ncx/">
  <head><meta name="dtb:uid" content="urn:uuid:synthetic-book"/></head>
  <docTitle><text>Synthetic EPUB</text></docTitle>
  <navMap>
{nav_points}
  </navMap>
</ncx>
"""
        if malformed_toc:
            toc_ncx = "<ncx><broken>"
        selected_title_body = title_body or (
            "<h1>Contents</h1><p>This unlisted spine page must not be exported.</p>"
        )
        title_xhtml = f"""<?xml version="1.0" encoding="UTF-8"?>
<html xmlns="http://www.w3.org/1999/xhtml">
  <head><title>Navigation</title></head>
  <body>{selected_title_body}</body>
</html>
"""
        chapter_one_xhtml = """<?xml version="1.0" encoding="UTF-8"?>
<html xmlns="http://www.w3.org/1999/xhtml">
  <head><title>Document One</title></head>
  <body>
    <h1>Document Heading One</h1>
    <p>Read <strong>bold words</strong>, <em>quiet words</em>, and
      <a href="https://example.com/read?q=1#part">the source</a>.<br/>Next line.</p>
    <ul>
      <li>First <strong>item</strong></li>
      <li>Second item</li>
    </ul>
    <img src="../images/pixel.gif?cache=1#preview" alt="Pixel art"/>
  </body>
</html>
"""
        chapter_two_xhtml = """<?xml version="1.0" encoding="UTF-8"?>
<html xmlns="http://www.w3.org/1999/xhtml">
  <head><title>Document Two</title></head>
  <body>
    <h2>Internal Heading</h2>
    <blockquote>Remember <em>this</em> line.</blockquote>
    <p>Use <code>print()</code> carefully.</p>
    <pre><code>first line
second line</code></pre>
  </body>
</html>
"""

        with zipfile.ZipFile(path, "w") as zf:
            zf.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
            zf.writestr("META-INF/container.xml", container_xml)
            zf.writestr("content.opf", content_opf)
            zf.writestr("toc.ncx", toc_ncx)
            zf.writestr("text/title.xhtml", title_xhtml)
            zf.writestr("text/chapter-one.xhtml", chapter_one_xhtml)
            zf.writestr("text/chapter-two.xhtml", chapter_two_xhtml)
            zf.writestr("images/pixel.gif", PIXEL_GIF)
        return SyntheticEpub(path=path, image_bytes=PIXEL_GIF)

    return create


@pytest.fixture
def synthetic_epub(epub2_factory: Callable[..., SyntheticEpub]) -> SyntheticEpub:
    return epub2_factory()
