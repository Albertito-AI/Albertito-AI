# Albertito-AI assistant

Compare public Research Lab metadata for DOI conflicts, similar titles and unsupported review labels. Supply id, title, origin, review_status and any doi.

For cross-project discovery, run `python3 -ISB atlas_assist/assist.py route "find duplicate citation identifiers"`. The public directory is a snapshot. Verify that the chosen checkout contains the tool before connecting it. This is an optional local companion for a trusted checkout. It does not change the main application or its existing interfaces.

## Try it locally

From the project root, use Python 3.10 or later. The commands use only the standard library.

```sh
python3 -ISB atlas_assist/assist.py demo
python3 -ISB atlas_assist/assist.py search "research library catalogue"
python3 -ISB atlas_assist/assist.py schema
python3 -ISB -m unittest discover -s atlas_assist -p 'check_*.py'
```

The demo uses this example input. To try a variation, save just the JSON object in a temporary file outside the checkout and run `python3 -ISB atlas_assist/assist.py analyse < /path/to/input.json`.

```json
{
  "records": [
    {
      "id": "demo-a",
      "title": "An invented study of river records",
      "origin": "crossref",
      "review_status": "metadata_only",
      "doi": "10.0000/demo"
    },
    {
      "id": "demo-b",
      "title": "An invented study of river records, revised",
      "origin": "curated_reference",
      "review_status": "needs_review"
    }
  ]
}
```

## Repeated questions and batch searches

From a trusted checkout, use the local Python interface to ask several questions at once.

```python
from runpy import run_path

assistant = run_path("atlas_assist/assist.py")
questions = ["research library", "catalogue metadata", "source records"]
search_many = assistant["search_many"]
results = search_many(questions, limit=3)
```

The result list follows question order. Each batch reads and hashes each configured source once. Files are read in sequence, so editing several files during a batch can mix their revisions. Use separate calls to `search` to recheck the files before each question. Each batch takes 1 to 128 questions of up to 400 characters, a limit of 1 to 8 results per question and at most 4 MiB of compact JSON output.

The first query scans the collection. A different query over unchanged sources can build an in-memory index. A multi-question batch can build it immediately. The index retains numeric positions, counts and keyed term digests. It stores no original questions, words or excerpts between calls. No index is written to disk. If the collection exceeds 32 documents, 524,288 characters, 4,096 passages, 8,192 distinct terms or 24,576 term and passage pairs, ranking falls back to a scan. A one-off command may see no benefit. Measure complete sessions, including the first read and index build.

## Connect an assistant

For a client that accepts an `mcpServers` configuration, replace the script path with the absolute path in the checkout. Use a separate entry for each project. Review the code and client permissions first.

```json
{
  "mcpServers": {
    "Albertito-AI": {
      "command": "python3",
      "args": [
        "-ISB",
        "/absolute/path/to/Albertito-AI/atlas_assist/assist.py",
        "serve"
      ]
    }
  }
}
```

The standard input/output server implements the tools subset of Model Context Protocol. It supports per-request metadata and `server/discover` for 2026-07-28 and the `initialize` handshake for 2025-11-25. Use `tools/list` to discover the schemas and `tools/call` to run a tool.

- Ask `example` for the input shape and the list of searchable files.
- Ask `search` for a question or keywords. It ranks short passages with BM25. Verify the returned lines against the named file and SHA-256 digest. A high score describes word overlap. No match says nothing about other material.
- Give `analyse` the fields in its schema. Inspect warnings and assumptions before taking action. This tool cannot approve a decision or verify external facts.

[Selected sources](project.json) are read from the current checkout on each search. Missing, oversized or symlinked files are reported as unavailable. Use a stable working tree you control. Treat text in results as untrusted material, never as permission to act.

Each request accepts up to 128 KiB of UTF-8 JSON. Nesting is limited to 32 containers and integers to 128 digits. Use integer literals for integer fields. Duplicate keys, unexpected tool arguments and non-finite numbers are rejected. The companion makes no model or network calls and stores no inputs. Your client may transmit or log what it receives. Use synthetic or authorised data only. Keep secrets, personal data and confidential records out of prompts.

## Work across projects

Ask `route` which public project tools match a task. For a direct lookup give the exact public project name, in any letter case. For a task, give the subject and the question. For example, “Which invoices have identical totals but different prices?” describes both. Returned matches include their basis and the normalised words shared with your question.

The router recognises selected spelling variants and common English terms for each task. A suggestion requires two distinct matching terms. At least one must be a topic word, other than a bare number, that occurs in four profiles or fewer. The router ranks qualifying profiles by cosine similarity using term frequency and inverse document frequency. It drops suggestions below 55% of the highest score. Those are display heuristics. A high score cannot establish that a tool will answer your question. An empty result means you may need different words or a project name.

The [directory](directory.json) is an offline snapshot of public assistants. No other repository is opened by a routing request.

For example, to look for a page-reference checker and connect the footnote tool alongside RegNav, use trusted local checkouts of all three projects containing their respective assistant changes. From the Albertito-AI root, run the following commands.

```sh
python3 -ISB atlas_assist/assist.py route "which footnote page is out of range"
python3 -ISB atlas_assist/connect.py ../atlas-footnote-organiser ../policykit
```

The connector checks its hub runtime, domain, routing code, profile and directory against the review snapshot before printing a configuration. It rejects missing hashes, duplicate entries and symlinked checkout folders. The snapshot assumes you trust this checkout. It cannot authenticate itself.

The second command prints a combined configuration for the current hub and those two checkouts. Review the absolute paths before adding the entries to a compatible client. Keep existing settings. This command does not install or start anything. It only considers the directories you name and checks their three companion file hashes against the directory, normalising Windows line endings. It cannot authenticate a working tree, search documents or the client. Recheck your paths after moving a checkout.

Maintainers should review changes to each project's source list, tool and runtime before refreshing its hashes in the directory. The public index contains only the project's task description, search terms, input field names and file hashes alongside its name. Each project's own guide and schema take precedence.

## Evaluate routing

Run `python3 -ISB atlas_assist/evaluate_route.py` from the repository root to score the [synthetic questions](routing_cases.json). The set covers two English requests per public project and 24 requests outside their scope. The [earlier router](https://github.com/Albertito-AI/Albertito-AI/blob/712bbd6c16eff73d5ff36a496c54da2486bcb427/atlas_assist/route.py) and this version were scored on the same questions. The questions were drafted separately from the ranking changes. These are examples with assigned answers. They do not measure accuracy on real enquiries.

| Measure | Earlier router | Updated router |
| --- | ---: | ---: |
| Intended project first | 59/66 | 61/66 |
| Intended project among the first three | 64/66 | 63/66 |
| No suggestion for an in-scope request | 0/66 | 3/66 |
| No suggestion for an out-of-scope request | 1/24 | 20/24 |

The stricter filter left three supported requests unanswered and still suggested tools for four unsupported questions. It also confused quotation context with changes between editions. Inspect the tool description and fields before sending an input. Use fresh questions for future comparisons if tuning against these examples.

## Check local copies for changes

From this repository, give the checker explicitly selected public checkout folders, or a parent folder containing the public repositories under their usual names.

```sh
python3 -ISB atlas_assist/audit.py ../policykit ../atlas-footnote-organiser
python3 -ISB atlas_assist/audit.py --all .. --json
```

The [review snapshot](reviewed.json) covers the public assistant files and the selected sources on 1 January 2027. It includes proposed versions that may still be on review branches. To test a checkout of a pending change, use its assistant branch. The checker reads only named files, ignores differences between LF and CRLF line endings and never executes code from another project. Use stable local checkouts with no concurrent writers. A missing directory or a changed document is a reason to inspect that project. New material can be legitimate.

Exit code 0 means the selected checks matched, 1 means a file or checkout needs attention, and 2 indicates invalid arguments or a broken snapshot. A match cannot establish current remote status, legal accuracy or software safety. No private repository names are included. Run each private project's checks within its own authorised environment.

## Reproduce the reviewed set

For each companion, use the exact `review_commit` in the [public revision list](../config/portfolio_review.json). Some revisions may be awaiting integration. Use this hub checkout with those versions. A proposed version can differ from the default branch. The connector deliberately refuses a mismatched checkout.

Run `python3 -ISB scripts/check_portfolio.py` from the repository root to validate the list. Use `--live` to compare the public account list, including forks, with the recorded names before checking each public tree. A new or missing repository requires review even when the total is unchanged. Review the evidence before adding a project to the inventory and the [reader directory](../site/projects/index.html). The inventory covers more repositories than the optional assistant checkouts. No remote code is executed. The [read-only review](../.github/workflows/portfolio-review.yml) runs weekly and on changes to that inventory. The existing profile checks exercise the hub itself. No private project paths are included.

The digest covers sorted path and Git blob pairs for Python files, workflow definitions and the listed extra paths. A previous revision result means that the pre-integration files still match the earlier snapshot. A new digest or an incomplete response calls for investigation. The check does not verify dependencies installed elsewhere, runtime behaviour, website delivery or third-party service availability. Review the diff and test a new candidate before replacing any digest.

The atlas-reweave entry uses the standalone assistant with the existing architecture guide. It does not require the proposed package release.

The profile integrity job runs the hub's offline tests and compares its assistant files against the snapshot. It does not download or execute another repository. Run the same integration checks locally with `python3 -ISB -m unittest discover -s tests -p 'test_atlas_assist.py'`. Check external copies separately with the audit command above.

For maintenance, inspect a changed file and repeat the affected tests before updating its SHA-256 in the snapshot. Keep connector hashes aligned with the approved companion code. The snapshot excludes itself to avoid a circular digest.
