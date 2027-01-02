# Check the evidence for a project

Open the [public project directory](https://albertito-ai.github.io/Albertito-AI/projects/) and choose an exercise. Make a decision, inspect the sources and compare your reasoning with the guide. Each entry links a question to a particular revision. A new file may legitimately differ from that record.

[Read the seminar guide to 18 papers](papers.md) for worked questions, evidence limits and links to dated editions.

## Work offline

From this repository, use a trusted Python 3.10 or later. No packages, account or access token are needed. No code from the project being checked is imported. The program reads files and prints results without writing a cache.

```sh
python3 -ISB reproduction/verify.py
python3 -ISB reproduction/verify.py --project sg-th-disclosure-data
python3 -ISB reproduction/verify.py --project sg-th-disclosure-data --root ../sg-th-disclosure-data --json
python3 -ISB reproduction/verify.py --all .. --json
```

The last command expects one folder per project under the parent. Use static, trusted local checkouts. Compare files with the listed revision using their original line endings. The verifier treats links, missing files and unreadable paths as unavailable. It does not guard against a concurrent actor replacing directories. A successful check returns 0, a difference or missing file returns 1, and an invalid inventory or argument returns 2.

For a source that changes, read the diff before updating a digest. Retain older editions for comparison. Record the source date, the observed passage and the interpretation separately. A digest can verify file identity within the scope of the record. It cannot verify the interpretation, the safety of software or independent peer review.

## Compare methods

Read [comparison methods and measurements](comparisons/README.md). Use identical inputs and keep the quality criterion fixed. Report the time including setup as well as repeated use where relevant. A faster wrong answer fails. The comparator listed for a fork is the upstream project. Some capabilities are specific to the fork.

The public exercise inventory and the current repository monitor have different purposes. Exercises preserve source versions. The monitor follows maintained code and configuration. Run the regression checks from the repository root.

```sh
python3 -ISB -m unittest discover -s tests -p 'test_reproduction.py'
python3 -ISB scripts/check_portfolio.py
```
