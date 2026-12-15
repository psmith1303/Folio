"""The front end loads nothing from another origin.

The CSP (web/server.py, security_middleware) allows only 'self' for scripts
and connections, and pdf.js is vendored under /lib/pdfjs. A CDN URL added to
the page or a module would pass every server test and then be blocked in the
browser, so scan the shipped static files (outside the vendored lib) for
absolute URLs.
"""

import re
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "web" / "static"

# A URL literal: right after a quote, backtick or "(" (src=, href=, import
# from, fetch(, url(), with or without a scheme.
URL_LITERAL = re.compile(r"""["'`(]\s*((?:https?:)?//[A-Za-z0-9][^"'`)\s]*)""")

# Never fetched: a base for new URL() to parse a relative URL. The .invalid
# TLD can't resolve.
NOT_FETCHED = {"https://folio.invalid"}


def shipped_files():
    for p in sorted(STATIC.rglob("*")):
        rel = p.relative_to(STATIC)
        if p.is_file() and rel.parts[0] != "lib" and p.suffix in {
                ".js", ".mjs", ".html", ".css", ".json"}:
            yield rel, p


def test_scan_covers_the_page_and_its_modules():
    names = {str(rel).replace("\\", "/") for rel, _ in shipped_files()}
    assert {"index.html", "app.js", "sw.js", "app.css",
            "modules/viewer.js"} <= names


def test_no_url_points_at_another_origin():
    found = []
    for rel, p in shipped_files():
        for m in URL_LITERAL.finditer(p.read_text(encoding="utf-8")):
            if m.group(1) not in NOT_FETCHED:
                found.append(f"{rel}: {m.group(1)}")
    assert found == []


def test_the_scan_catches_a_cdn_script_and_import():
    for text in ('<script src="https://cdn.jsdelivr.net/npm/pdfjs-dist/pdf.mjs">',
                 'import * as x from "https://cdn.example.org/x.mjs";',
                 "fetch('//cdn.example.org/a.json')",
                 "url(https://fonts.example.com/f.woff2)"):
        assert URL_LITERAL.search(text), text
