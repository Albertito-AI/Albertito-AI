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

Each request accepts up to 128 KiB of UTF-8 JSON. Use integer literals for integer fields. Duplicate keys, unexpected tool arguments and non-finite numbers are rejected. The companion makes no model or network calls and stores no inputs. Your client may transmit or log what it receives. Use synthetic or authorised data only. Keep secrets, personal data and confidential records out of prompts.

## Work across projects

Ask `route` which public project tools match a task. It ranks short descriptions using term frequency and inverse document frequency with cosine similarity. It ignores single common terms and drops matches below 45% of the best score. The cut-off is a display heuristic. Try a more specific question if the result is empty. The [directory](directory.json) is an offline snapshot of public assistants. No other repository is opened by a routing request.

For example, to look for a page-reference checker and connect the footnote tool alongside RegNav, use trusted local checkouts of all three projects containing their respective assistant changes. From the Albertito-AI root, run the following commands.

```sh
python3 -ISB atlas_assist/assist.py route "which footnote page is out of range"
python3 -ISB atlas_assist/connect.py ../atlas-footnote-organiser ../policykit
```

The second command prints a combined configuration for the current hub and those two checkouts. Review the absolute paths before adding the entries to a compatible client. Keep existing settings. This command does not install or start anything. It only considers the directories you name and checks their three companion file hashes against the directory, normalising Windows line endings. It cannot authenticate a working tree, search documents or the client. Recheck your paths after moving a checkout.

Maintainers should review changes to each project's source list, tool and runtime before refreshing its hashes in the directory. The public index contains only the project's task description, search terms, input field names and file hashes alongside its name. Each project's own guide and schema take precedence.
