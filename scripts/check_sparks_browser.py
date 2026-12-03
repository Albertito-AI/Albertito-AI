"""Verify the public Research Lab entry, sharing and non-JavaScript fallback.

The legacy script filename keeps existing workflow references compatible.
"""
from __future__ import annotations

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import threading
from urllib.parse import parse_qs, urlencode, urljoin, urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
CANONICAL = "https://albertito-ai.github.io/Albertito-AI/"


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


def require(condition, message):
    if not condition:
        raise AssertionError(message)
    print("PASS:", message, flush=True)


def check_entry(browser, entry_url):
    target = urljoin(entry_url, "lab/")
    record = json.loads((ROOT / "site/lab/data/regnav.json").read_text())
    scenario = next(item for item in record["scenarios"] if item["id"] == "watch-source-changed")
    errors = []
    context = browser.new_context(viewport={"width": 1280, "height": 900})
    page = context.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(entry_url, wait_until="networkidle", timeout=60000)
    page.wait_for_url(re.compile(re.escape(target) + r"(?:[?#]|$)"), timeout=30000)
    page.wait_for_function("document.querySelector('#scenario-select')?.options.length > 0")
    page.wait_for_function("document.querySelector('#catalog-results')?.children.length > 0")
    expect(page.locator("#lab-app")).to_have_attribute("aria-busy", "false")
    require("Research Lab" in page.title(), "The root entry opens the Research Lab")
    require(not page.locator(".hero-sparks").count(), "The research hero contains no retired mascot")
    require(not page.get_by_role("link", name=re.compile("dance floor", re.I)).count(),
            "Research navigation does not advertise the retired Dance Floor")
    require(not re.search(r"\bSparks\b", page.locator("body").inner_text()),
            "The active Research Lab presents its useful work without mascot branding")

    parameters = {"scenario": scenario["id"], "record": record["generated_at"],
                  "private": "ENTRY_PRIVATE_SENTINEL"}
    page.goto(entry_url + "?" + urlencode(parameters) + "#replay",
              wait_until="networkidle", timeout=60000)
    page.wait_for_url(re.compile(re.escape(target) + r"\?"), timeout=30000)
    expect(page.locator("#scenario-select")).to_have_value(str(record["scenarios"].index(scenario)))
    parts = urlsplit(page.url)
    require(parse_qs(parts.query) == {"scenario": [scenario["id"]], "record": [record["generated_at"]]}
            and parts.fragment == "replay",
            "The root entry preserves a public example and drops unrelated query values")
    page.set_viewport_size({"width": 375, "height": 812})
    require(page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"),
            "The research entry fits a mobile viewport")
    require(not errors, "The root entry and restored example produce no page errors")
    context.close()

    fallback = browser.new_context(java_script_enabled=False)
    fallback_page = fallback.new_page()
    fallback_page.goto(entry_url, wait_until="networkidle", timeout=60000)
    links = [link for link in fallback_page.get_by_role("link").all()
             if urljoin(entry_url, link.get_attribute("href") or "") == target]
    require(bool(links), "The root entry has an ordinary Research Lab link without JavaScript")
    links[0].click()
    fallback_page.wait_for_url(target, timeout=30000)
    require("Research Lab" in fallback_page.title(), "The fallback link opens the Research Lab")
    require(fallback_page.get_by_role("link", name="profile repository", exact=True).is_visible(),
            "The Lab retains an accessible source route without JavaScript")
    catalogue = json.loads((ROOT / "site/lab/data/catalog.json").read_text())
    require(fallback_page.locator("#catalog-results .catalog-card h3").all_text_contents()
            == [item["title"] for item in catalogue["items"]],
            "Every curated catalogue title is readable in initial HTML without JavaScript")
    require(fallback_page.locator("#catalog-results .item-links a").count() > 0,
            "The static catalogue exposes ordinary crawlable source links")
    fallback.close()


def check_boundary_game(browser, entry_url):
    """Follow the Arcade's own links and finish a round in each case family."""
    context = browser.new_context(viewport={"width": 375, "height": 812})
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        arcade = urljoin(entry_url, "math-arcade/")
        page.goto(arcade)
        page.get_by_role("link", name="Play Boundary Detective", exact=True).click()
        expect(page.locator("#model-list input")).to_have_count(2)
        for family in ("springs", "erasures", "spectra", "circuits"):
            page.goto(urljoin(arcade, f"boundary-detective/?case={family}&seed=7"))
            expect(page.locator("#family")).to_have_value(family)
            expect(page.locator("#seed")).to_have_text("7")
            expect(page.locator("#probes button").first).to_be_disabled()
            page.locator("#model-list label").first.click()
            page.locator("#predict").click()
            page.locator("#probes button:enabled").first.click()
            page.locator("#probes button:enabled").first.click()
            expect(page.locator("#ledger tr")).to_have_count(2)
            expect(page.locator("#probes button:enabled")).to_have_count(0)
            page.locator("#decision").select_option("both")
            page.locator("#submit-case").click()
            expect(page.locator("#result")).to_be_visible()
            expect(page.locator("#verdict")).to_contain_text("points")
            expect(page.locator("#ledger tr").first.locator("td")).to_have_count(3)
            require(page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"),
                    f"The {family} evidence table fits a mobile viewport")
            page.locator("#restart").click()
            expect(page.locator("#ledger tr")).to_have_count(0)
        page.goto(urljoin(arcade, "teaching/"))
        page.get_by_role("link", name="Boundary Detective classroom round").click()
        expect(page.locator("#classroom")).to_have_attribute("open", "")
        require(not errors, "Four playable families and the classroom route load without page errors")
    finally:
        context.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", help="Verify the canonical published root instead of local files")
    args = parser.parse_args()
    if args.url and args.url != CANONICAL:
        raise SystemExit("Published entry checks require the canonical GitHub Pages root.")
    readme = (ROOT / "README.md").read_text()
    require(not re.search(r"\bSparks\b", readme), "The main profile has no active mascot promotion")
    require("https://www.youtube.com/@chanxinghong" in readme
            and "https://albertito-ai.github.io/Albertito-AI/lab/" in readme,
            "The profile retains its YouTube and Research Lab destinations")
    server = None
    if args.url:
        entry_url = args.url
    else:
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(ROOT / "site")))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        entry_url = f"http://127.0.0.1:{server.server_port}/"
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            try:
                check_entry(browser, entry_url)
                check_boundary_game(browser, entry_url)
            finally:
                browser.close()
    finally:
        if server:
            server.shutdown()
            server.server_close()
    print("PUBLIC_RESEARCH_ENTRY_VERIFIED", flush=True)


if __name__ == "__main__":
    main()
