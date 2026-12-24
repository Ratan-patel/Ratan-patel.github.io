#!/usr/bin/env python3
"""Dependency-free checks for the public GitHub Pages site.

Run from anywhere:
    python3 scripts/check_site.py
"""

from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
SITE_ORIGIN = "https://ratan-patel.github.io"
IGNORE_SCHEMES = ("mailto:", "tel:", "data:", "javascript:", "upi:", "skype:")


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.lang = ""
        self.title = ""
        self.description = ""
        self.viewport = False
        self.refs: list[str] = []
        self.images_without_alt: list[str] = []
        self._in_title = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag == "html":
            self.lang = values.get("lang") or ""
        elif tag == "title":
            self._in_title = True
        elif tag == "meta":
            name = (values.get("name") or "").lower()
            if name == "description":
                self.description = values.get("content") or ""
            elif name == "viewport":
                self.viewport = True
        elif tag == "img" and "alt" not in values:
            self.images_without_alt.append(values.get("src") or "<inline image>")

        for key in ("href", "src"):
            value = values.get(key)
            if value:
                self.refs.append(value)

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title += data


def local_target(page: Path, reference: str) -> Path | None:
    if reference.startswith("#") or reference.startswith(IGNORE_SCHEMES):
        return None
    parsed = urlsplit(reference)
    if parsed.scheme or parsed.netloc:
        return None
    path = unquote(parsed.path)
    if not path:
        return None
    target = ROOT / path.lstrip("/") if path.startswith("/") else page.parent / path
    if target.is_dir():
        target = target / "index.html"
    return target


def main() -> int:
    errors: list[str] = []
    pages = sorted(ROOT.glob("*.html")) + [ROOT / "lab" / "index.html", ROOT / "swastik-equator" / "index.html"]

    for page in pages:
        if not page.is_file():
            errors.append(f"missing page: {page.relative_to(ROOT)}")
            continue
        text = page.read_text(encoding="utf-8", errors="replace")
        parser = PageParser()
        parser.feed(text)
        rel = page.relative_to(ROOT)

        if not page.name.startswith("google"):
            if not parser.lang:
                errors.append(f"{rel}: missing <html lang>")
            if not parser.title.strip():
                errors.append(f"{rel}: missing <title>")
            if not parser.description.strip():
                errors.append(f"{rel}: missing meta description")
            if not parser.viewport:
                errors.append(f"{rel}: missing viewport meta")

        for image in parser.images_without_alt:
            errors.append(f"{rel}: image missing alt attribute: {image}")

        for reference in parser.refs:
            target = local_target(page, reference)
            if target is not None and not target.exists():
                errors.append(f"{rel}: broken local reference: {reference}")

        if re.search(r"github\.com/Ratan-patel/[^\"' ]+/(?:tree|blob)/arena/", text, re.I):
            errors.append(f"{rel}: contains a stale arena branch link; use main")

        for block in re.findall(
            r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
            text,
            flags=re.I | re.S,
        ):
            try:
                json.loads(block)
            except json.JSONDecodeError as exc:
                errors.append(f"{rel}: invalid JSON-LD: {exc}")

    for required in ("robots.txt", "sitemap.xml", ".nojekyll"):
        if not (ROOT / required).is_file():
            errors.append(f"missing required site file: {required}")

    sitemap = ROOT / "sitemap.xml"
    if sitemap.is_file():
        try:
            root = ET.parse(sitemap).getroot()
            namespace = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
            for loc in root.findall("s:url/s:loc", namespace):
                url = (loc.text or "").strip()
                if not url.startswith(SITE_ORIGIN):
                    continue
                path = url[len(SITE_ORIGIN) :].lstrip("/") or "index.html"
                if not (ROOT / path).is_file():
                    errors.append(f"sitemap.xml: URL has no source file: {url}")
        except ET.ParseError as exc:
            errors.append(f"sitemap.xml: invalid XML: {exc}")

    if errors:
        print(f"Site check failed ({len(errors)} issue(s)):\n")
        for error in errors:
            print(f"  ✗ {error}")
        return 1

    print(f"Site check passed: {len(pages)} public pages, local links, metadata, JSON-LD and sitemap.")
    return 0


if __name__ == "__main__":
    sys.exit(main())