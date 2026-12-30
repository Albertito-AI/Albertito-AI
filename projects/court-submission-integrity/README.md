# Court Submission Integrity

**An inspectable preflight report for submissions, not an automated judge.**

A standalone program prepared for **Albert Tan Sin Hon**, with AI-assisted
implementation. Research alpha `0.1.0a1`, 1 November 2026. Working title, not a
cleared brand. No court affiliation, endorsement, operational approval or adoption
is claimed. [Authorship](AUTHORS.md) · [Rights](RIGHTS.md) · [Validation](docs/VALIDATION.md)

## Public source location

This independently runnable project is hosted in the public research hub at
`Albertito-AI/Albertito-AI`, under `projects/court-submission-integrity`.
It is not part of RegNav and has no runtime dependency on another portfolio project.
A separate `Albertito-AI/court-submission-integrity` repository has **not** been
created. The hub is the publication location because the available connection
can publish files and commits but cannot create a repository. No main-profile
presentation, existing application code, licence or scheduler is changed.

This is publication of a research source snapshot, **not** a tagged formal release,
a hosted service, an authenticated court integration or a production deployment.
See the [publication record](docs/PUBLICATION.md).

## Run the program

Download or clone this repository and change into this project directory:

```sh
cd projects/court-submission-integrity
python -m unittest discover -s tests -v
python -m court_integrity examples/adverse.json --output demo-adverse
python -m court_integrity.intake examples/intake_submission.txt --sources examples/intake_sources.json --jurisdiction FICTIONAL --output demo-intake
```

Open `demo-adverse/report.html` or `demo-intake/report.html` in a browser. Each
report also has a JSON representation. Output directories must not already exist;
the parent directory must exist. A successful CLI exit means that a report was
written, **not** that a submission is accurate, admissible or fit to file.

The core and text/Markdown/DOCX intake use Python's standard library. No API key,
model call, network connection or paid service is needed. Python 3.10+ is the
compatibility target; the actual local tests used **CPython 3.13.5 on Linux**.
**Security update, 22 November 2026: PDF intake now requires Linux and `pypdf`
installed in the same Python interpreter or virtual environment. Windows, macOS
and other unsupported platforms reject PDF input instead of parsing it without
verified resource limits.** Core, TXT/Markdown and DOCX behaviour is retained.
The PDF worker ignores `PYTHONPATH` and user-site packages; use a virtual
environment and install `.[pdf]` there. The program installs nothing itself.

**Temporary PDF restriction.** The [upstream advisory](https://github.com/py-pdf/pypdf/security/advisories/GHSA-rvrg-hgq3-7xhv)
covers pypdf versions below 7.5.0. The optional 7.4.2 floor addresses earlier
issues. Keep untrusted PDFs out of this workflow. For a fictional fixture from
a trusted source, set `COURT_TRUSTED_PDF_SHA256` for one invocation to the
independently approved lowercase SHA-256 digest of that fixture. A missing,
malformed or different digest stops extraction before the parser opens the
document. Never generate an approval automatically from incoming material.
Review the release and repeat the isolation and fidelity checks before lifting
this restriction.

PDF parsing has a 1 GiB address-space cap, 35 CPU seconds, a 45-second parent
deadline and a 16 MiB result-file cap, with stricter existing soft and hard OS
limits retained. The optional external `jbig2dec` helper is disabled; text streams
requiring it are refused.
Unavailable limits, worker failure or partial output stop the operation. These
are resource controls, not filesystem/network containment or permission to use
real case files. Tests specifically requiring Linux or the optional parser skip
when those prerequisites are absent; platform-rejection tests still run.

This mirror receives the bounded PDF security change from the now-established
[dedicated project](https://github.com/Albertito-AI/court-submission-integrity).
The original publication account above and historical validation records remain
as provenance; continuing feature development is in the dedicated repository.
See the [new validation record](docs/VALIDATION_2026-11-22_PDF.md) and
[threat model](docs/THREAT_MODEL.md) for scope and limits.

Other fictional checks:

```sh
python -m court_integrity examples/matched.json --output demo-matched
python -m court_integrity examples/unknown.json --output demo-unknown
```

Even `matched.json` remains `HUMAN_REVIEW_REQUIRED`. The absent-source example
preserves uncertainty rather than treating unavailable material as fabrication.

## What is implemented

| Area | Implemented check | Boundary |
| --- | --- | --- |
| Document intake | TXT/Markdown, bounded DOCX, optional text-bearing PDFs; selected SG/UK neutral-citation candidates | No OCR, exhaustive citation recognition or automatic source retrieval |
| Pinpoints | Explicit paragraph, section, physical PDF-page and printed-page locators against supplied text | Locator types remain distinct; source transcription is not authenticated |
| Quotations | Whitespace-only quotation comparison and matches elsewhere in the supplied source | Textual matching does not establish legal support, context or truth |
| Evidence linkage | Missing sources, absent passages, incomplete extraction and unanchored annotations | Detailed review requires explicit annotations; not all claims are extracted |
| Consistency | Conflicting annotated values within the same context, party position, scenario and unit | Opposing accounts and alternative pleadings are kept separate |
| Arithmetic and chronology | Explicit decimal sums and declared date ordering | No automatic factual verification or legal deadline calculation |
| Argument structure | Missing references/premises and cycles in an explicit dependency graph | Not a general evaluator of coherence, logical validity or legal merits |
| Document production | Declared requests, responses and linked document records | No privilege, proportionality or disclosure-duty decision |
| Reporting | Escaped local HTML, JSON, input digests, itemised findings and explicit unknowns | No truth percentage, credibility score or automatic filing decision |

This is **not** an upload-any-document factuality or hallucination detector. It
identifies bounded discrepancies in supplied material and makes the next review
questions visible. No allegation is declared false merely because a source is
missing, and no person is recorded as having reviewed a claim without such evidence.

## Examples and reproducibility

All fixtures are original fictional exercises. This source publication includes
TXT and JSON inputs and the generators. Bulky generated reports, historical
machine-specific logs and the prebuilt DOCX/PDF demonstration binaries remain in
the owner's preserved original archive; they are not necessary to run the program
or its 87-test suite. Reports are generated by the commands above.

The optional demonstration generator `examples/make_intake_documents.py` creates
DOCX/PDF versions when the developer-only `python-docx` and `reportlab` packages
are already available. Invoke it from this directory with
`python -m examples.make_intake_documents`. These packages are not core runtime
requirements. The generator does not download or install anything.

## Development direction and safeguards

Read the [product brief](docs/PRODUCT_BRIEF.md), [input contract](docs/INPUT_CONTRACT.md),
[integration design](docs/INTEGRATION_DESIGN.md), [global roadmap](docs/GLOBAL_ROADMAP.md),
[research references](docs/RESEARCH_SOURCES.md) and [threat model](docs/THREAT_MODEL.md).

The next substantive gates are permitted authoritative-source resolution,
independently labelled accuracy evaluation, source-grounded semantic review and
jurisdiction-specific profiles. Court adapters, human authentication, production
security, accessibility and real-user efficiency remain unverified or unimplemented.
A court should not automatically reject, sanction or rank a litigant using this alpha.

Use only fictional or independently cleared inputs in a trusted local environment.
Never commit real court submissions, privileged or sealed documents, client or
student records, credentials or generated reports containing private information.
Public inspectability is not an open-source licence. [RIGHTS.md](RIGHTS.md) remains
unchanged, and no other repository's licence is imported into this project.
