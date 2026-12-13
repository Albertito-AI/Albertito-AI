"""Find relevant public tools without importing or executing other repositories."""
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import re

_DIRECTORY = Path(__file__).with_name("directory.json")
_STOP = set(("a an and are can check compare do does find for from give help how i id in is it "
             "me missing my need of on or project records review show the to tool use what "
             "where which with within would you").split())


def _words(text):
    for word in re.findall(r"[^\W_]+", text.casefold()):
        if word not in _STOP and len(word) > 1:
            yield word[:-1] if len(word) > 4 and word.endswith("s") and not word.endswith("ss") else word


def route(query, limit=3):
    """Rank project profiles by TF-IDF cosine similarity, without forced matches."""
    raw = _DIRECTORY.read_bytes()
    records = json.loads(raw)
    profiles, frequency = [], Counter()
    for row in records:
        words = Counter(_words(" ".join([row["project"], row["task"], *row["fields"]])))
        words.update(_words(row["terms"]))
        profiles.append(words)
        frequency.update(words.keys())

    def vector(counts):
        weights = {w: (1 + math.log(n)) * math.log((1 + len(records)) / frequency[w])
                   for w, n in counts.items() if w in frequency}
        norm = math.sqrt(sum(v * v for v in weights.values()))
        return {w: v / norm for w, v in weights.items()}

    goal = vector(Counter(_words(query)))
    matches = []
    for row, profile in zip(records, profiles):
        shared = sorted(profile.keys() & goal.keys())
        # A single common term gives little evidence for choosing a project.
        if not shared or (len(shared) == 1 and frequency[shared[0]] > 3):
            continue
        weights = vector(profile)
        score = sum(weights[w] * goal[w] for w in shared)
        matches.append({"project": row["project"], "task": row["task"],
                        "fields": row["fields"], "matched": shared,
                        "repository": "https://github.com/Albertito-AI/" + row["project"],
                        "similarity": round(score, 5)})
    matches.sort(key=lambda row: (-row["similarity"], row["project"]))
    if matches:
        # Avoid filling the list with distant matches to incidental vocabulary.
        best = matches[0]["similarity"]
        matches = [row for row in matches if row["similarity"] >= best * 0.45]
    return {"matches": matches[:limit], "directory_sha256": sha256(raw).hexdigest(),
            "scope": "Public task descriptions only. Similarity does not establish suitability.",
            "next": ("Open the matching checkout and inspect its example and schema before use."
                     if matches else "Specify a subject, source format or project name.")}
