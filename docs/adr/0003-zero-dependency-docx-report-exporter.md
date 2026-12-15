---
status: accepted
---

# Zero-Dependency Word Report Exporter and Jargon-Free Editorial Output

Academic editors read, annotate, and forward QA reports in Word (`.docx`) and should never see internal orchestration identifiers (`dedup_key`, `fatal_override`, `online_status`, `.md` filenames, `[Pxxx]`/`[Lxxx]` codes, `A3.3`/`D5` rule IDs, or English severity enums). We therefore add a zero-dependency Python script `skills/peer-review/scripts/export_docx.py` that renders a fixed, uniform `.docx` editorial template (`<manuscript_stem>_同行评审质检报告.docx`) directly from structured JSON, stripping all internal identifiers, translating every severity label to Chinese, displaying a 1-sentence human-readable Chinese judgment criterion alongside 1–3 verbatim sentences per Finding, and collapsing cross-axis duplicates so each defect is detailed only once.

## Considered Options

- **Let the LLM write Markdown reports freely**: Produces inconsistent layouts across runs, leaks internal prompt identifiers into human-facing prose, and forces editors to convert `.md` to `.docx` manually.
- **Require `python-docx` third-party library**: Breaks zero-dependency portability for non-technical colleagues running the skills out of the box.

## Consequences

- Every `.docx` report has identical typography, tables, severity color coding, shaded verbatim quote blocks, and section numbering across runs and models.
- Zero LLM tokens are spent authoring OOXML markup, and zero `pip install` steps are required.
- When users drag a `.docx` into a chat UI (which renders pages as images without exposing a local path), the workflow degrades gracefully without mislabeling the upload as a PDF and still produces the exact same `.docx` QA Report.
