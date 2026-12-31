"""Check public discovery, published URLs and selected file formats without authentication."""
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPSConnection
import json
from urllib.parse import urlsplit, urljoin
import xml.etree.ElementTree as ET

DOMAIN = "alberttansinhon.com"
ROOT = "https://" + DOMAIN
HUB = "https://albertito-ai.github.io/Albertito-AI"
ACADEMY = ROOT + "/academy/faculties"
EXTRA = [
    ACADEMY + "/courses", ACADEMY + "/practice", ACADEMY + "/practice-workbook.zip",
    ROOT + "/academy/courses/", ROOT + "/cohortframe/", ROOT + "/research-agent/",
    ROOT + "/research-agent/healthz", ROOT + "/.well-known/agent-card.json",
    ROOT + "/math-arcade/", ROOT + "/math-arcade/matches/",
    ROOT + "/math-arcade/olympiad/", ROOT + "/math-arcade/research/",
    ROOT + "/atlas-footnote-organiser/", ROOT + "/atlas-footnote-organiser/formatter/",
    ROOT + "/atlas-footnote-organiser/diagnostics/health",
    ROOT + "/thq/", ROOT + "/thq/issues/2026-number-1/", ROOT + "/sport-governance/",
    "https://thehumanquestionjournal.com/", "https://albertito-ai.github.io/atlas-footnote-organiser/",
    HUB + "/", HUB + "/math-arcade/", HUB + "/public-library/",
]
ALLOWED = {urlsplit(a).netloc for a in EXTRA} | {DOMAIN, "www." + DOMAIN}
LIMIT = 2_500_000


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def request(url, *, mode="head"):
    for _ in range(4):
        parsed = urlsplit(url)
        require(parsed.scheme == "https" and parsed.netloc in ALLOWED and not parsed.fragment,
                "Unknown public origin")
        path = parsed.path or "/"
        require(path.startswith("/") and not path.startswith("//") and not parsed.query
                and "\\" not in path and ".." not in path and "%" not in path.lower().replace("%20", ""),
                "Invalid route")
        conn = HTTPSConnection(parsed.netloc, timeout=12)
        try:
            method = "GET" if mode == "body" else "HEAD"
            conn.request(method, path, headers={"User-Agent": "Atlas-Public-Links/1.0"})
            r = conn.getresponse()
            if r.status in (301, 302, 303, 307, 308):
                target = urljoin(url, r.getheader("Location", ""))
                require(urlsplit(target).netloc == parsed.netloc, "Unexpected cross-site redirect")
                url = target
                continue
            if method == "HEAD" and r.status in (404, 405, 501):
                mode = "body"
                continue
            require(r.status == 200, "HTTP " + str(r.status))
            if mode == "body":
                data = r.read(LIMIT + 1)
                require(0 < len(data) <= LIMIT, "Unexpected document size")
                return data
            require(r.getheader("Content-Length") != "0", "Empty response")
            return b""
        finally:
            conn.close()
    raise ValueError("Too many redirects")


def sitemap(data):
    tree = ET.fromstring(data)
    urls = [e.text or "" for e in tree.findall("{*}url/{*}loc")]
    require(463 <= len(urls) <= 2000 and len(set(urls)) == len(urls), "Check sitemap count")
    require(all(u.startswith(ROOT + "/") and urlsplit(u).netloc == DOMAIN for u in urls),
            "Non-canonical sitemap origin")
    for p in ("/", "/writings/preprints/pze6u/preprint.pdf", "/ibol/metadata/library.csv",
              "/math-arcade/", "/music/song-catalogue/world/"):
        require(ROOT + p in urls, "Missing " + p)
    return urls


def catalogue(data):
    listing = json.loads(data)["mainEntity"]
    records = listing["itemListElement"]
    ids = {row["item"]["@id"] for row in records}
    require(len(ids) == len(records) == listing["numberOfItems"] >= 171, "Check work records")
    require(all(isinstance(k, str) and k.strip() for k in ids), "Missing identifier")


def check(url):
    try:
        request(url)
        return True
    except Exception as error:
        print("Unverified", repr(url)[:250], type(error).__name__, flush=True)
        return False


def main():
    urls = list(EXTRA)
    failures = 0
    for route, validator in (("/sitemap.xml", sitemap), ("/catalogue/catalogue.json", catalogue)):
        try:
            urls.extend(validator(request(ROOT + route, mode="body")) or [])
        except Exception as error:
            failures += 1
            print("Review", route, type(error).__name__)
    with ThreadPoolExecutor(max_workers=3) as pool:
        verified = sum(pool.map(check, urls))
    print("Public routes verified", verified, "of", len(urls))
    return int(bool(failures or verified != len(urls)))


if __name__ == "__main__":
    raise SystemExit(main())
