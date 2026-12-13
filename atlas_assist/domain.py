"""Triage public Research Lab records without modifying the catalogue."""
import html
import itertools
import re
import unicodedata
from urllib.parse import unquote

DESCRIPTION = (
    "Compare public Research Lab metadata for DOI conflicts, similar titles and "
    "unsupported review labels. Supply id, title, origin, review_status and any doi."
)

_RECORD = {
    "type": "object", "additionalProperties": False,
    "required": ["id", "title", "origin", "review_status"],
    "properties": {
        "id": {"type": "string", "minLength": 1, "maxLength": 100},
        "title": {"type": "string", "minLength": 1, "maxLength": 500},
        "doi": {"type": "string", "maxLength": 300},
        "origin": {"type": "string", "enum": ["crossref", "curated_reference"]},
        "review_status": {"type": "string", "enum": [
            "metadata_only", "source_inspected", "needs_review",
        ]},
    },
}
SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["records"],
    "properties": {"records": {
        "type": "array", "minItems": 1, "maxItems": 50, "items": _RECORD,
    }},
}
EXAMPLE = {"records": [
    {"id": "demo-a", "title": "An invented study of river records",
     "origin": "crossref", "review_status": "metadata_only", "doi": "10.0000/demo"},
    {"id": "demo-b", "title": "An invented study of river records, revised",
     "origin": "curated_reference", "review_status": "needs_review"},
]}


def _doi(value):
    # Follow the Research Lab import convention. Syntax does not prove registration.
    value = html.unescape(value.strip())
    if re.match(r"https?://(?:dx\.)?doi\.org/", value, re.I):
        value = re.split(r"[?#]", value.split("/", 3)[3], maxsplit=1)[0]
    value = unquote(re.sub(r"^doi:\s*", "", value, flags=re.I)).lower()
    if (len(value) <= 240 and re.fullmatch(r'10\.[0-9]{4,9}/[^\s<>\\"#?{}]+', value)
            and not any(s in (".", "..") for s in value.split("/"))
            and not any(unicodedata.category(c).startswith("C") for c in value)):
        return value
    return None


def _title(value):
    return "".join(c for c in unicodedata.normalize("NFKC", value).casefold() if c.isalnum())


def analyse(data: dict) -> dict:
    """Use the Dice coefficient on character trigrams, including unspaced scripts."""
    records = data["records"]
    issues, pairs, titles, grams, dois = [], [], [], [], []
    seen = set()
    for i, row in enumerate(records):
        title = _title(row["title"])
        titles.append(title)
        grams.append({title[k:k + 3] for k in range(len(title) - 2)})
        doi = _doi(row.get("doi", ""))
        dois.append(doi)
        flags = []
        if not title:
            flags.append("check_title")
        if not row["id"].strip() or row["id"] in seen:
            flags.append("check_record_id")
        seen.add(row["id"])
        if not doi and (row["origin"] == "crossref" or row.get("doi")):
            flags.append("check_doi")
        if row["origin"] == "crossref" and row["review_status"] == "source_inspected":
            flags.append("metadata_import_cannot_establish_inspection")
        if flags:
            issues.append({"row": i + 1, "flags": flags})

    for a, b in itertools.combinations(range(len(records)), 2):
        size = len(grams[a]) + len(grams[b])
        exact = bool(titles[a]) and titles[a] == titles[b]
        score = 2 * len(grams[a] & grams[b]) / size if size else None
        if dois[a] and dois[a] == dois[b]:
            reason = "same_doi" if exact else "same_doi_check_titles"
        elif exact or (score is not None and score >= 0.80):
            reason = "check_distinct_versions" if dois[a] and dois[b] else "compare_sources"
        else:
            continue
        pairs.append({"rows": [a + 1, b + 1], "reason": reason,
                      "title_dice": round(score, 4) if score is not None else None})

    pairs.sort(key=lambda p: (not p["reason"].startswith("same_doi"), -(p["title_dice"] or 0)))
    return {
        "rows_checked": len(records), "issues": issues,
        "candidate_count": len(pairs), "first_20_pairs": pairs[:20],
        "basis": "One-based rows. Same DOI, equal normalised titles or title trigram Dice at least 0.80.",
        "next": "Check original sources and version histories before merging. No record was verified.",
    }
