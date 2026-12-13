"""Verify the December discovery release before notifying IndexNow once."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener

BASE = Path(__file__).resolve().parents[2]
PROOF = json.loads((BASE / "config/ibol-indexnow.json").read_text())["targets"]
ENDPOINT = "https://api.indexnow.org/indexnow"
RELEASE = {
    "official": ("alberttansinhon.com", "/", {
        "": "Commission an article or research brief",
        "work-with-albert/": "commissioned-writing",
        "for-agents/": "Follow the JSON Feed",
        "writings/migrant-care-labour-singapore-austria/": "2926",
        "catalogue/": "commissioned-writing",
    }),
    "github": ("albertito-ai.github.io", "/Albertito-AI/", {
        "lab/": "In Whose Keeping",
        "public-library/": "commissioned-writing",
    }),
}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def verify_and_submit(target, fetch, send=False):
    host, prefix, pages = RELEASE[target]
    base = "https://" + host + prefix
    key = PROOF[target]["key"]
    if len(key) != 32 or any(c not in "0123456789abcdef" for c in key):
        raise ValueError("Invalid public proof format")
    proof = base + key + ".txt"
    if PROOF[target]["host"] != host or PROOF[target]["keyLocation"] != proof:
        raise ValueError("Host or path does not match the reviewed release")
    if fetch(proof) != key.encode():
        raise ValueError("Ownership proof was unavailable or changed")
    urls = []
    for path, marker in pages.items():
        url = base + path
        if marker.encode() not in fetch(url):
            print("Skipped stale page", url)
            continue
        urls.append(url)
    if not urls:
        raise ValueError("None of the reviewed changes are visible")
    body = json.dumps(dict(host=host, key=key, keyLocation=proof, urlList=urls)).encode()
    status = fetch(ENDPOINT, body) if send else "preview"
    print(json.dumps(dict(host=host, urls=urls, payload_sha256=sha256(body).hexdigest(),
                          response=status, submitted=send)))
    return status, len(urls)


def request(url, body=None):
    headers = {"User-Agent": "Albertito-AI/DiscoveryReview"}
    if body is not None:
        if url != ENDPOINT:
            raise ValueError("Unexpected notification endpoint")
        headers["Content-Type"] = "application/json; charset=utf-8"
    with build_opener(NoRedirect).open(Request(url, data=body, headers=headers), timeout=20) as response:
        if body is not None:
            return response.status
        if response.status != 200 or response.geturl() != url:
            raise ValueError("Could not verify the exact public route")
        return response.read(2_000_000)


def test():
    for name, (host, prefix, markers) in RELEASE.items():
        base = "https://" + host + prefix
        key = PROOF[name]["key"]
        fixture = {base + path: marker.encode() for path, marker in markers.items()}
        fixture[base + key + ".txt"] = key.encode()
        posts = []

        def offline(url, body=None):
            if body is None:
                return fixture[url]
            assert url == ENDPOINT
            posts.append(json.loads(body))
            return 202

        assert verify_and_submit(name, offline) == ("preview", len(markers))
        assert posts == []
        fixture[base + next(iter(markers))] = b"old content"
        assert verify_and_submit(name, offline, True) == (202, len(markers) - 1)
        assert posts[0]["urlList"] == [base + path for path in list(markers)[1:]]
        fixture[base + key + ".txt"] = b"invalid"
        try:
            verify_and_submit(name, offline, True)
        except ValueError:
            assert len(posts) == 1
        else:
            raise AssertionError("Failed to reject invalid ownership proof")


if __name__ == "__main__":
    opts = argparse.ArgumentParser(description=__doc__)
    opts.add_argument("--submit", action="store_true")
    args = opts.parse_args()
    if not args.submit:
        print("OFFLINE TESTS ONLY. Response codes below are simulated.")
        test()
    else:
        failed = False
        for name in RELEASE:
            try:
                status, count = verify_and_submit(name, request, True)
                failed |= status not in (200, 202) or count != len(RELEASE[name][2])
            except (HTTPError, OSError, ValueError) as exc:
                print(name, type(exc).__name__, getattr(exc, "code", "no response"))
                failed = True
        raise SystemExit(int(failed))
