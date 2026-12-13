#!/usr/bin/env python3
"""Validate the isolated Design 2.0 artifact before Cloudflare deployment."""

from __future__ import annotations

import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse


PUBLIC_ORIGIN = "https://knopkavpn.onlinedesk.online"
REQUIRED_FILES = (
    "index.html",
    "styles.css",
    "android/index.html",
    "ios/index.html",
    "macos/index.html",
    "windows/index.html",
    "assets/app-button-black-a.png",
)


class ReferenceParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.references: list[str] = []

    def handle_starttag(self, _tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        for attribute in ("href", "src", "poster"):
            value = values.get(attribute)
            if value:
                self.references.append(value)


def local_target(root: Path, document: Path, reference: str) -> Path | None:
    if reference.startswith(("#", "mailto:", "tel:", "data:", "javascript:")):
        return None
    parsed = urlparse(reference)
    if parsed.scheme or parsed.netloc or not parsed.path or parsed.path == "/":
        return None
    if parsed.path.startswith("/"):
        return root / parsed.path.lstrip("/")
    return document.parent / parsed.path


PUBLIC_PAGES = {
    Path("index.html"): f"{PUBLIC_ORIGIN}/",
    Path("android/index.html"): f"{PUBLIC_ORIGIN}/android/",
    Path("ios/index.html"): f"{PUBLIC_ORIGIN}/ios/",
    Path("macos/index.html"): f"{PUBLIC_ORIGIN}/macos/",
    Path("windows/index.html"): f"{PUBLIC_ORIGIN}/windows/",
}


def main() -> int:
    if len(sys.argv) != 2:
        print(f"Usage: {Path(sys.argv[0]).name} SITE_ROOT", file=sys.stderr)
        return 2

    root = Path(sys.argv[1]).resolve()
    errors: list[str] = []
    if not root.is_dir():
        print(f"Main site root does not exist: {root}", file=sys.stderr)
        return 1

    for relative in REQUIRED_FILES:
        path = root / relative
        if not path.is_file() or path.stat().st_size == 0:
            errors.append(f"required file is missing or empty: {relative}")

    html_files = sorted(root.rglob("*.html"))
    for document in html_files:
        text = document.read_text(encoding="utf-8")
        relative = document.relative_to(root)
        expected_url = PUBLIC_PAGES.get(relative)
        if expected_url is not None:
            if f'<meta property="og:url" content="{expected_url}">' not in text:
                errors.append(f"{relative} has an unexpected og:url")
            if f'<link rel="canonical" href="{expected_url}">' not in text:
                errors.append(f"{relative} has an unexpected canonical URL")
        if "https://knopka.onlinedesk.online" in text:
            errors.append(f"{relative} still references the storefront domain")

        parser = ReferenceParser()
        parser.feed(text)
        for reference in parser.references:
            target = local_target(root, document, reference)
            if target is not None and not target.exists():
                errors.append(f"{relative} references missing file: {reference}")

    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1

    print(f"Main site OK: {len(html_files)} HTML files, all local references resolved")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
