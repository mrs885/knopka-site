#!/usr/bin/env python3
"""Validate the static storefront before publishing it to GitHub Pages."""

from __future__ import annotations

import sys
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse


REQUIRED_FILES = (
    "index.html",
    "pending.html",
    "found.html",
    "notfound.html",
    "error.html",
)

INDEX_MARKERS = (
    'id="device-id"',
    'data-months="1"',
    'data-months="3"',
    'data-months="12"',
    'var DEFAULT_DEVICE_ID = "A481A059-CDC8-424A-A5C4-9004794C9152"',
    "765 ₽",
    "2520 ₽",
    "Публичная оферта",
)

PAGE_MARKERS = {
    "pending.html": (
        "/api/payment/today?device_id=",
        'resultUrl("/found.html")',
        'resultUrl("/notfound.html")',
        "MAX_WAIT_MS = 120000",
        'cache: "no-store"',
    ),
    "found.html": ("Платёж найден", "Обновить статус подписки"),
    "notfound.html": (
        'id="retry-btn"',
        "Подтверждение платежа задерживается",
        "/api/payment/today?device_id=",
        'resultUrl("/found.html")',
        'resultUrl("/pending.html")',
    ),
    "error.html": ("Что-то пошло не так", "payment_create_failed"),
}

FORBIDDEN_TEXT = re.compile(r"\bVPN\b|ВПН", re.IGNORECASE)


class ReferenceParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.references: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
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


def main() -> int:
    if len(sys.argv) != 2:
        print(f"Usage: {Path(sys.argv[0]).name} SITE_ROOT", file=sys.stderr)
        return 2

    root = Path(sys.argv[1]).resolve()
    errors: list[str] = []

    if not root.is_dir():
        print(f"Storefront root does not exist: {root}", file=sys.stderr)
        return 1

    for relative in REQUIRED_FILES:
        path = root / relative
        if not path.is_file() or path.stat().st_size == 0:
            errors.append(f"required file is missing or empty: {relative}")

    index = root / "index.html"
    if index.is_file():
        index_text = index.read_text(encoding="utf-8")
        for marker in INDEX_MARKERS:
            if marker not in index_text:
                errors.append(f"index.html is missing marker: {marker}")

    for relative, markers in PAGE_MARKERS.items():
        path = root / relative
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        for marker in markers:
            if marker not in text:
                errors.append(f"{relative} is missing payment-flow marker: {marker}")

    html_files = sorted(root.rglob("*.html"))
    for document in html_files:
        text = document.read_text(encoding="utf-8")
        if FORBIDDEN_TEXT.search(text):
            errors.append(
                f"{document.relative_to(root)} contains a forbidden VPN mention"
            )

        parser = ReferenceParser()
        parser.feed(text)
        for reference in parser.references:
            target = local_target(root, document, reference)
            if target is not None and not target.exists():
                errors.append(
                    f"{document.relative_to(root)} references missing file: {reference}"
                )

    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1

    print(f"Storefront OK: {len(html_files)} HTML files, all local references resolved")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
