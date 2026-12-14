# Peer Review QA

Canonical domain language for the academic manuscript peer-review quality assurance skills repository. Every skill, checklist, and script in this repository uses these exact terms.

## Manuscript & Inputs

**Manuscript**:
The primary submitted academic paper (`.docx`) under peer-review evaluation.
_Avoid_: Paper, document, file, draft

**Supplementary Material**:
Auxiliary files submitted alongside a Manuscript (such as `Supplementary Table S1` or `Supplementary Figure S1`) that hold extended data, sequences, or protocols omitted from the main text.
_Avoid_: Appendix, attachment, extra files

**Article Type**:
The methodological classification assigned during triage (`A1 Clinical`, `A2 Basic`, `A3 Composite`, `B1 Systematic Review`, `B2 Meta-analysis`, `C Review`) that determines which Disclosed Domains apply.
_Avoid_: Category, genre, paper kind

**Audit Inventory**:
The structured manifest extracted from a Manuscript and its Supplementary Materials listing exact counts of sections, paragraphs, tables, figures, and references before any axis begins.
_Avoid_: Summary, file list, outline

## Review Architecture

**Axis**:
One of four independent evaluation dimensions (`methodology`, `data-integrity`, `results-claims`, `references`) run in its own isolated context so strengths in one dimension never mask defects in another.
_Avoid_: Dimension, pillar, step, section

**Disclosed Domain**:
An out-of-context specialist rule file under `review-standards/domains/` loaded on demand only when triage matches its discipline, Article Type, or ethics trigger.
_Avoid_: Prompt pack, template, appendix

## Findings & Scoring

**Finding**:
A single discrete quality defect, risk, or verification gap discovered on one Axis, bound to an Evidence Anchor and assigned a Severity.
_Avoid_: Issue, comment, critique, bug

**Evidence Anchor**:
The exact verifiable location of a Finding in the unpacked Manuscript or Supplementary Material (paragraph ID `[Pxx]`, table ID, figure ID, or reference number, plus a short verbatim quote).
_Avoid_: Citation, pointer, line reference

**Severity**:
The fixed five-level classification of a Finding: `FATAL` (-8 pts), `MAJOR` (-3 pts), `MINOR` (-1 pt, capped per axis), `ADVISORY` (0 pts, human judgement), and `VERIFY` (0 pts, external check required).
_Avoid_: Priority, weight, level, grade

**Dedup Key**:
A canonical short topic slug attached to a Finding (e.g., `sample-size-insufficient`, `rescue-missing-pten`) so the scoring script deducts at most once when the same underlying defect surfaces on multiple Axes.
_Avoid_: Issue ID, tag, group

**Fatal Override**:
The rule that any `FATAL` Finding forces the overall risk rating to High Risk regardless of the numerical 100-point total.
_Avoid_: Hard fail, auto-reject, red flag

**QA Report**:
The final Simplified Chinese structured inspection report saved beside the Manuscript (`<manuscript>_质检报告.md`) for internal editors, paired with a compact chat summary.
_Avoid_: Review letter, feedback, evaluation
