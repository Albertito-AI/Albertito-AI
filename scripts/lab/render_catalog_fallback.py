#!/usr/bin/env python3
"""Render the curated catalogue into initial HTML for readers and crawlers.

JavaScript progressively replaces this same result container with the
interactive catalogue. This uses the existing public catalogue, preserving
attribution and reuse limits; the separately refreshed reference collection
is not presented as Albert's own work.
"""
import argparse
from html import escape
import json
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2] / "site" / "lab"
START = "<!-- BEGIN STATIC CATALOGUE -->"
END = "<!-- END STATIC CATALOGUE -->"


def text(value):
    return escape(str(value or ""), quote=True)


def safe_link(value):
    try:
        url = urlsplit(value)
        return url.scheme in {"https", "http"} and bool(url.netloc) and not (url.username or url.password)
    except (TypeError, ValueError):
        return False


def render(catalogue):
    cards, seen = [], set()
    for item in catalogue["items"]:
        identifier = item["id"]
        if identifier in seen:
            raise ValueError(f"Duplicate catalogue id: {identifier}")
        seen.add(identifier)
        links = " ".join(f'<a href="{text(link["url"])}">{text(link.get("label", "Open source"))}</a>' for link in item.get("links", []) if safe_link(link.get("url")))
        authors = "; ".join(item.get("authors", []))
        rights = item.get("rights", {})
        rights_link = f' <a href="{text(rights["url"])}">Reuse terms</a>' if safe_link(rights.get("url")) else ""
        details = "".join(f'<p>{text(value)}</p>' for value in [item.get("limitation"), item.get("verification", {}).get("scope"), rights.get("summary")] if value)
        cards.append(f'''<article class="catalog-card" data-item-id="{text(identifier)}">
<div class="catalog-card-top"><span class="item-type">{text(item.get("type", "Public work"))}</span><span class="label label-plain">{text(item.get("maturity"))}</span></div>
<h3>{text(item["title"])}</h3>{f'<p class="item-authors">{text(authors)}</p>' if authors else ''}
<p class="item-description">{text(item.get("description"))}</p>
<div class="item-links">{links}</div>
<details class="item-details"><summary>Source, scope and reuse</summary>{details}{rights_link}</details>
</article>''')
    return START + "\n" + "\n".join(cards) + "\n" + END


def update(root=ROOT, check=False):
    catalogue = json.loads((root / "data/catalog.json").read_text(encoding="utf-8"))
    path = root / "index.html"
    html = path.read_text(encoding="utf-8")
    block = render(catalogue)
    if START not in html:
        empty = '<div id="catalog-results" class="catalog-grid" tabindex="-1" aria-label="Catalog results"></div>'
        if empty not in html:
            raise ValueError("Missing catalogue result container")
        updated = html.replace(empty, empty[:-6] + block + "</div>")
    else:
        if html.count(START) != 1 or html.count(END) != 1:
            raise ValueError("Ambiguous static catalogue markers")
        before, after_start = html.split(START, 1)
        _, after = after_start.split(END, 1)
        updated = before + block + after
    if check and updated != html:
        raise ValueError("Static catalogue is stale; run scripts/lab/render_catalog_fallback.py")
    if not check:
        path.write_text(updated, encoding="utf-8")
    return {"status": "current" if check else "rendered", "curated_entries": len(catalogue["items"])}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        print(json.dumps(update(check=args.check)))
    except (ValueError, KeyError, OSError) as error:
        raise SystemExit(f"Static catalogue failed: {error}")
