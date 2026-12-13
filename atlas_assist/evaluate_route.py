"""Score synthetic prompts for each public project and for out-of-scope requests."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def evaluate(route):
    raw = (HERE / "routing_cases.json").read_bytes()
    cases = json.loads(raw)
    projects = json.loads((HERE / "directory.json").read_text(encoding="utf-8"))
    if len(set(case["query"] for case in cases)) != len(cases):
        raise ValueError("Use unique evaluation questions")
    coverage = Counter(c["project"] for c in cases if c["project"] is not None)
    if coverage != Counter({item["project"]: 2 for item in projects}):
        raise ValueError("Refresh the evaluation set for the public directory")
    positive = {"total": 0, "first": 0, "top_three": 0, "abstained": 0}
    negative = {"total": 0, "abstained": 0}
    for case in cases:
        expected = case["project"]
        matches = [m["project"] for m in route(case["query"], limit=3)["matches"]]
        if expected is None:
            negative["total"] += 1
            negative["abstained"] += int(not matches)
        else:
            positive["total"] += 1
            positive["first"] += int(matches[:1] == [expected])
            positive["top_three"] += int(expected in matches)
            positive["abstained"] += int(not matches)
    if not negative["total"]:
        raise ValueError("Include out-of-scope prompts")
    return {"cases_sha256": sha256(raw).hexdigest(), "projects": len(coverage),
            "in_scope": positive, "out_of_scope": negative,
            "scope": "Synthetic English prompts only. No user traffic or model was evaluated."}


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    from route import route
    print(json.dumps(evaluate(route), indent=2))
