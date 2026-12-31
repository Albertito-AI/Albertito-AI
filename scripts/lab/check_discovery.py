#!/usr/bin/env python3
"""Stop publication when public canonical routes become undiscoverable.

IBOL and shared maths pages intentionally canonicalise to the author's domain. The root page
is an alternate entry for /lab/, and the embed remains intentionally noindex.
"""
import json
from html.parser import HTMLParser
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2] / "site"
BASE = "https://albertito-ai.github.io/Albertito-AI/"

# Branded routes also checked against the public sitemap by the link audit.
MATHS_MIRRORS = {
    "math-arcade/boardroom/": "math-arcade/boardroom/",
    "math-arcade/boundary-detective/": "math-arcade/boundary-detective/",
    "math-arcade/club-pilot/": "math-arcade/club-pilot/",
    "math-arcade/field-notes/": "math-arcade/field-notes/",
    "math-arcade/": "math-arcade/",
    "math-arcade/olympiad/": "math-arcade/olympiad/",
    "math-arcade/olympiad/odd-parcel/": "math-arcade/olympiad/odd-parcel/",
    "math-arcade/olympiad/rank/": "math-arcade/olympiad/rank/",
    "math-arcade/rank/": "math-arcade/rank/",
    "math-arcade/teaching/": "math-arcade/teaching/",
    "maths-arcade-research/": "math-arcade/research/",
    "tan-rank-lab/": "tan-rank-lab/",
    "tan-rank-lab/manual/": "tan-rank-lab/manual/"
}


class Metadata(HTMLParser):
    def __init__(self):
        super().__init__()
        self.canonical = []
        self.noindex = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "link" and "canonical" in attrs.get("rel", "").lower().split():
            self.canonical.append(attrs.get("href", ""))
        if tag == "meta" and attrs.get("name", "").lower() in {"robots", "googlebot", "bingbot"}:
            self.noindex |= bool({"noindex", "none"} & set(attrs.get("content", "").lower().replace(",", " ").split()))


def check(root=ROOT):
    sitemap = [node.text for node in ET.parse(root / "sitemap.xml").findall(".//{*}loc")]
    errors = []
    if len(sitemap) != len(set(sitemap)):
        errors.append("Duplicate sitemap URLs")
    canonical_pages = set()
    for path in sorted(root.rglob("*.html")):
        relative = path.relative_to(root).as_posix()
        metadata = Metadata()
        metadata.feed(path.read_text(encoding="utf-8"))
        if relative == "ibol/embed.html":
            if not metadata.noindex:
                errors.append("IBOL embed must retain its intentional noindex directive")
            continue
        if metadata.noindex:
            errors.append(f"Unexpected noindex in {relative}")
        if len(metadata.canonical) != 1:
            errors.append(f"Expected one canonical in {relative}")
            continue
        canonical = metadata.canonical[0]
        local_route = relative[:-10] if relative.endswith("index.html") else relative
        expected = BASE + local_route
        if relative == "index.html":
            expected = BASE + "lab/"
        elif local_route in MATHS_MIRRORS:
            expected = "https://alberttansinhon.com/" + MATHS_MIRRORS[local_route]
        elif relative.startswith("ibol/"):
            expected = "https://alberttansinhon.com/" + local_route.removesuffix(".html")
        if canonical != expected:
            errors.append(f"Incorrect canonical in {relative}: {canonical}")
        if canonical.startswith(BASE) and relative != "index.html":
            canonical_pages.add(canonical)
            if canonical not in sitemap:
                errors.append(f"Canonical page absent from sitemap: {relative}")
    for url in sitemap:
        if not url or url not in canonical_pages:
            errors.append(f"Sitemap URL lacks a canonical local HTML page: {url}")
    if errors:
        raise ValueError("\n".join(errors))
    return {"status": "passed", "canonical_pages": len(canonical_pages), "sitemap_urls": len(sitemap)}


if __name__ == "__main__":
    try:
        print(json.dumps(check()))
    except (ValueError, OSError, ET.ParseError) as error:
        raise SystemExit(f"Discovery check failed: {error}")
