"""Find relevant public tools without importing or executing other repositories."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import unicodedata

_DIRECTORY = Path(__file__).with_name("directory.json")
_STOP = set((
    "a an and any are as at be by can could check compare current did do does each find "
    "first for from full give had has have help how i id in into is it its keep me my "
    "need new no of old on one only or our out please project proposed record report "
    "review same show should single some supply than that the their them there these "
    "this to tool two use using was we were what when where which will with within "
    "would you your"
).split())

# Additional vocabulary describes the data and decision in each tool's public task.
# Terms support discovery only. They do not confer additional capabilities.
_RELATED = {
    "Albertito-AI": "paper publication bibliographic import inspection deduplicate similarity",
    "AlberTito-MasterMind": "wave opposite circular observation synchronisation outlier average",
    "evtalbert": "attempt success failure incomplete recorded target elapsed duration average",
    "policykit": "withdrawal unsupported reliance depend reference pinpoint proposition remove",
    "symbolon": "bill line subtotal cancel discrepancy item amount mismatch",
    "piepowder": "address coordinate percentage correct error excluded flagged disputed",
    "tallystick": "revised update late cutoff recorded correction match final result",
    "regnav-source-watch": "edit dependency revised modification affected track revisit amendment",
    "cohortframe": "caption display screen short long reader pace word shorten redistribute",
    "court-submission-integrity": "caveat exception limitation legal brief omission qualify quote",
    "channel-income-os": "audience source composition shares CTR performance viewer decline",
    "CommCode": "interruption unfinished recovery overlap shared edit path conflict restore",
    "IMIKWON": "estimate spend pricing response charge byte limit second pass draft",
    "bounties": "reward payout compensation category level label requirement acceptance",
    "datasette": "schema database field documented stale renamed credit documentation",
    "format-si-unit": "equivalent scale precision rounding millimetre quantity metric",
    "jscad-planner": "CAD coordinates axes translation mirror position rotation inverted",
    "readme_renderer": "Python PyPI distribution render directive rst file extension type",
    "atlas-opsbook": "trigger example counterexample missed false positive negative condition",
    "open-humanities-journal": "numbering range printed order contents duplicate overlap",
    "law-phd-thesis-template": "reference register source log citation assertion tracked date",
    "atlas-quant": "simulation commission buy sell account charge exchange balance",
    "atlas-open-mathematics": "prime solution impossible inconsistent constraint linear solve",
    "atlas-reweave": "upstream downstream outdated stale result rerun decision invalidated",
    "atlas-agent-school-public": "learner retry failed attempt progress repeat remedial",
    "atlas-research-library-public": "archive provenance permission verify hash metadata reuse",
    "colibri-atlas": "move moved edition passage revised extract location text offset",
    "mattpocock-skills-atlas": "manual automated call allowed agent trigger invoke setting",
    "rea-atlas": "test claim commit run verified simulated draft revision mismatch",
    "haze-lens": "environmental timeline measurement reading pollution timestamp capture",
    "sport-governance-and-administration": "participant returned again people counted range benchmark",
    "sg-th-disclosure-data": "guidance issuer code year jurisdiction comparison obligation",
    "atlas-footnote-organiser": "bibliography link title page reference conflict retracted withdrawn",
}

# Normalise only the selected lexical variants, keeping abbreviations and numbers.
_ALIASES = {
    "licence": "license", "programme": "program",
    "catalog": "catalogue", "metre": "meter", "millimeter": "millimetre",
    "synchronization": "synchronisation", "organizer": "organiser",
    "judgment": "judgement", "changed": "change", "changing": "change",
    "revised": "revision", "edited": "edit", "returned": "return",
    "dependence": "depend", "dependent": "depend", "supporting": "support",
    "supported": "support", "withdrawn": "withdrawal", "removed": "remove",
    "classification": "classify", "classified": "classify", "omitted": "omission",
    "quoted": "quote", "quotation": "quote", "qualification": "qualify",
    "invocation": "invoke", "invoked": "invoke", "rendering": "render",
    "overlapping": "overlap", "conflicting": "conflict", "supplied": "supply",
    "correctly": "correct", "people": "participant",
    "calculated": "calculate", "timing": "time",
    "trading": "trade", "retried": "retry", "repeated": "repeat",
}


def _words(text):
    for word in re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", text).casefold()):
        if len(word) > 4 and word.endswith("ies"):
            word = word[:-3] + "y"
        elif len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
            word = word[:-1]
        word = _ALIASES.get(word, word)
        if word not in _STOP and len(word) > 1:
            yield word


@lru_cache(maxsize=1)
def _index(raw):
    """Reuse the last catalogue only while its exact bytes remain unchanged."""
    records = json.loads(raw)
    profiles, frequency = [], Counter()
    for row in records:
        topics = set(_words(row["terms"] + " " + _RELATED.get(row["project"], "")))
        words = Counter(_words(" ".join([row["project"], row["task"], *row["fields"]])))
        words.update(topics)
        profiles.append((words, topics))
        frequency.update(words.keys())
    return records, profiles, frequency


def route(query, limit=3):
    """Rank task descriptions. Require corroborating terms or an explicit project name."""
    raw = _DIRECTORY.read_bytes()
    records, profiles, frequency = _index(raw)

    def vector(counts):
        weights = {w: (1 + math.log(n)) * math.log((1 + len(records)) / frequency[w])
                   for w, n in counts.items() if w in frequency}
        norm = math.sqrt(sum(v * v for v in weights.values()))
        return {w: v / norm for w, v in weights.items()}

    goal = vector(Counter(_words(query)))
    lookup = unicodedata.normalize("NFKC", query).strip().casefold()
    matches = []
    for row, (profile, topics) in zip(records, profiles):
        name = row["project"]
        explicit = lookup == name.casefold()
        shared = sorted(profile.keys() & goal.keys())
        # Single words such as "Singapore" or a year are not enough to infer intent.
        if not explicit and (len(shared) < 2 or not any(
                w in topics and not w.isdecimal() and frequency[w] <= 4 for w in shared
        )):
            continue
        weights = vector(profile)
        score = sum(weights[w] * goal[w] for w in shared)
        matches.append({"project": name, "task": row["task"],
                        "fields": list(row["fields"]), "matched": shared,
                        "repository": "https://github.com/Albertito-AI/" + name,
                        "basis": "project name" if explicit else "task vocabulary",
                        "similarity": round(score, 5)})
        if explicit:
            matches = matches[-1:]
            break
    matches.sort(key=lambda row: (-row["similarity"], row["project"]))
    if matches:
        best = matches[0]["similarity"]
        matches = [row for row in matches if row["similarity"] >= best * 0.55]
    return {"matches": matches[:limit], "directory_sha256": sha256(raw).hexdigest(),
            "scope": "Public task vocabulary only. Similarity does not establish suitability.",
            "next": ("Open the matching checkout and inspect its example and schema before use."
                     if matches else "Give the exact public project name or describe both the subject and the task.")}
