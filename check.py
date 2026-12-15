#!/usr/bin/env python3
"""Gate for the site. Exit code 0 means the committed pages match the data and are well formed.

    python3 check.py
"""
from __future__ import annotations

import json
import hashlib
import re
import sys
import xml.dom.minidom
from html.parser import HTMLParser
from pathlib import Path

import build

ROOT = Path(__file__).resolve().parent
REQUIRED = ["slug", "title", "field", "date", "status", "short", "statements", "search_terms",
            "verified", "not_verified", "check", "links"]
errors: list[str] = []


def fail(msg: str) -> None:
    errors.append(msg)


class Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.hrefs: list[str] = []

    def handle_starttag(self, tag, attrs):
        for k, v in attrs:
            if k == "href" and v:
                self.hrefs.append(v)


# 1. Data is complete: every result says what was and was not checked, and how to check it.
slugs = set()
for r in build.RESULTS:
    for key in REQUIRED:
        if not r.get(key):
            fail(f"{r.get('slug', '?')}: missing or empty '{key}'")
    if not re.fullmatch(r"[a-z0-9-]+", r.get("slug", "")):
        fail(f"bad slug: {r.get('slug')!r}")
    if r["slug"] in slugs:
        fail(f"duplicate slug: {r['slug']}")
    slugs.add(r["slug"])
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", r.get("date", "")):
        fail(f"{r['slug']}: date is not YYYY-MM-DD")
    if not r.get("check", {}).get("commands"):
        fail(f"{r['slug']}: no check commands")
    if not r.get("links", {}).get("repo", "").startswith("https://github.com/Brsanch/"):
        fail(f"{r['slug']}: repo link is not under github.com/Brsanch")

# 2. Committed output is exactly what the generator produces (no hand edits, no stale pages).
expected = build.outputs()
pdf_assets = set()
publication_dois = set()
for r in build.PUBLICATIONS:
    rel = f"results/{r['slug']}/paper.pdf"
    pdf_assets.add(rel)
    path = ROOT / rel
    pub = r["publication"]
    if not isinstance(pub.get("featured"), bool):
        fail(f"{rel}: missing boolean featured flag")
    doi = build.citation_doi(r)
    if not doi or doi in publication_dois or doi != r["links"].get("doi"):
        fail(f"{rel}: missing, conflicting or duplicate preprint DOI")
    publication_dois.add(doi)
    if not pub.get("abstract") or not r["links"].get("doi"):
        fail(f"{rel}: missing abstract or DOI")
    if build.citation_pdf_url(r) != f"{build.BASE}/{rel}":
        fail(f"{rel}: wrong citation PDF URL")
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != pub.get("sha256"):
        fail(f"{rel}: missing PDF or digest mismatch")
    first, _, other = expected["publications/index.html"].partition("<h2>Other preprints</h2>")
    needle = f'href="{build.result_url(r)}"'
    if (first.count(needle), other.count(needle)) != ((1, 0) if pub.get("featured") else (0, 1)):
        fail(f"{rel}: missing, misplaced or duplicated in the preprint list")
for path in (ROOT / "results").glob("*/paper.pdf"):
    if path.relative_to(ROOT).as_posix() not in pdf_assets:
        fail(f"unlisted manuscript: {path}")
for rel, text in expected.items():
    path = ROOT / rel
    if not path.exists():
        fail(f"missing generated file: {rel} (run build.py)")
    elif path.read_text(encoding="utf-8") != text:
        fail(f"stale generated file: {rel} (run build.py)")
for path in (ROOT / "results").glob("*/index.html"):
    if path.parent.name not in slugs:
        fail(f"orphan page with no data entry: results/{path.parent.name}/")

# 3. Internal links resolve to generated files; sitemap and JSON parse.
base = build.BASE
for rel, text in expected.items():
    if not rel.endswith(".html"):
        continue
    parser = Links()
    parser.feed(text)
    for href in parser.hrefs:
        if any(href.startswith(x["url"]) for x in build.SITE.get("related", [])):
            continue  # separate project site under this host, built from its own repository
        if href.startswith(base):
            local = href[len(base):].lstrip("/")
            target = local + "index.html" if local == "" or local.endswith("/") else local
            if target not in expected and target not in pdf_assets:
                fail(f"{rel}: internal link does not resolve: {href}")
        elif not href.startswith("https://"):
            fail(f"{rel}: link is not https: {href}")
try:
    xml.dom.minidom.parseString(expected["sitemap.xml"])
    json.loads(expected["results.json"])
except Exception as exc:  # noqa: BLE001
    fail(f"sitemap.xml or results.json does not parse: {exc}")
for r in build.RESULTS:
    if build.result_url(r) not in expected["sitemap.xml"]:
        fail(f"{r['slug']}: not in sitemap")
    if build.result_url(r) not in expected["llms.txt"]:
        fail(f"{r['slug']}: not in llms.txt")

if errors:
    print("FAIL")
    for msg in errors:
        print("  -", msg)
    sys.exit(1)
print(f"OK: {len(build.RESULTS)} results, {len(expected)} generated files")
