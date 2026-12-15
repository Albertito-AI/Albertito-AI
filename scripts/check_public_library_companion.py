"""Check the public teaching companion, linked corrections and offline copies."""
import json
from pathlib import Path
import zipfile


def check(root):
    source = root / "site" / "public-library"
    library = json.loads((source / "catalogue.json").read_text(encoding="utf-8"))
    records = {record["id"]: record for record in library["items"]}
    assert len(records) == len(library["items"]) == library["coverage"]["catalogue_records"]
    companion = records["sport-governance-companion"]
    book = records["sport-governance-book"]
    book_doi = "https://doi.org/10.5281/zenodo.24531222"
    archive_doi = "https://doi.org/10.5281/zenodo.25232712"
    notice = "https://alberttansinhon.com/sport-governance/#corrections"
    assert book_doi in {entry["url"] for entry in book["links"]}
    assert companion["primary_url"] == archive_doi
    assert {archive_doi, notice, book_doi} <= {entry["url"] for entry in companion["links"]}
    html = (source / "index.html").read_text(encoding="utf-8")
    markdown = (source / "catalogue.md").read_text(encoding="utf-8")
    card = html.split('id="sport-governance-companion"', 1)[1].split('</article>', 1)[0]
    section = markdown.split("### " + companion["title"], 1)[1].split("\n##", 1)[0]
    for text in (card, section):
        for value in (archive_doi, notice, book_doi, companion["description"],
                      "57 cases", "22 original", "S03", "T08"):
            assert value in text, value
    assert notice in card.split("<details>", 1)[0]
    archive = "public-library-offline.zip"
    with zipfile.ZipFile(source / archive) as offline:
        assert offline.testzip() is None
        for name in ("catalogue.json", "catalogue.md"):
            assert offline.read(name) == (source / name).read_bytes(), name
        expected = html.replace('href="' + archive + '"',
                                'href="' + library["url"] + archive + '"')
        assert offline.read("index.html").decode("utf-8") == expected
    print(f"Verified {len(records)} catalogue IDs, teaching notice, citations and offline copies.")


if __name__ == "__main__":
    check(Path(__file__).resolve().parents[1])
