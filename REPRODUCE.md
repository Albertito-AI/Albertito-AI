# Research Lab · Reproducibility exercise

**Two catalogue records cite the same DOI under slightly different titles. What counts as a duplicate?**

Use the [2 January 2027 source snapshot](https://github.com/Albertito-AI/Albertito-AI/tree/67f90ab12d47bc1f5270300d13c34611a447c73d). Write down your decision and the passage or value on which it depends before opening the guide.

<details>
<summary>Review the reasoning</summary>

Compare the identifier, edition and original provider. Treat a shared identifier as a lead. Retain both records until the edition and provenance agree.

**Boundary of the conclusion**
Do not count a grouped search result as a second independent publication.

</details>

## Find the evidence

- [README.md](https://github.com/Albertito-AI/Albertito-AI/blob/67f90ab12d47bc1f5270300d13c34611a447c73d/README.md)
- [docs/AGENT_START_HERE.md](https://github.com/Albertito-AI/Albertito-AI/blob/67f90ab12d47bc1f5270300d13c34611a447c73d/docs/AGENT_START_HERE.md)
- [docs/RESEARCH_LAB.md](https://github.com/Albertito-AI/Albertito-AI/blob/67f90ab12d47bc1f5270300d13c34611a447c73d/docs/RESEARCH_LAB.md)
- [docs/LIBRARY_READING_PATHS.md](https://github.com/Albertito-AI/Albertito-AI/blob/67f90ab12d47bc1f5270300d13c34611a447c73d/docs/LIBRARY_READING_PATHS.md)
- [site/math-arcade/arcade-state.mjs](https://github.com/Albertito-AI/Albertito-AI/blob/67f90ab12d47bc1f5270300d13c34611a447c73d/site/math-arcade/arcade-state.mjs)

## Compare the workflow

Render a saved demonstration, change one input and identify which displayed result warrants a fresh run.

Use [Quarto execution and freeze](https://quarto.org/docs/projects/code-execution.html) as the reference point. Keep inputs and scoring criteria fixed. Record errors before comparing elapsed times.

- **Measure** Stale results identified and steps needed to recover the provenance trail.
- **Scope** Keep source data and scripts identical. Separate reading from rerunning the example.

This is a comparison design. It makes no claim of superiority.

## Check a local copy

The following command checks the selected bytes at the linked revision from the repository root using GNU coreutils. It reads local files only. If a file differs, check the revision and line endings before relying on it. A later revision may legitimately differ.

```sh
sha256sum --check <<'DIGESTS'
77ff877ae6391598544811da61f4af914128ceb6154e502024ceb108b7ef399c  README.md
490e8c0d0ccf457397b4c26c74124ce1294c56e55d2ae12b058d3fb5af04b950  docs/AGENT_START_HERE.md
007c537b3936e0b1d83b7843b77b5f29c2531318997c8e47c4b8f708f9fd2bb0  docs/RESEARCH_LAB.md
2e2da4312380f49a9ac62f290722f265791812abfa95547d188cd50129061c22  docs/LIBRARY_READING_PATHS.md
197bfb7cdaab5a46c50be9d2a9fb4534d67a310f7ae576128ff6c61933671162  site/math-arcade/arcade-state.mjs
DIGESTS
```

These digests check the selected files. They cannot establish the correctness of a decision. Keep your source revision, evidence, decision and any unresolved issue together.
