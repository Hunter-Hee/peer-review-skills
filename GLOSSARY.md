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
The exact human-readable location of a Finding in the Manuscript or Supplementary Material (such as `方法部分第 3 段`, `第 159–167 行（方法部分）`, `第 11 页 Table 1`, or `参考文献 [34]`), paired with 1–3 complete verbatim sentences from the source text. Internal `[Pxxx]` or `[Lxxx]` tags are never exposed in the final QA Report.
_Avoid_: Citation, pointer, line code, `[Pxx]` tag

**Severity**:
The fixed five-level classification of a Finding: `FATAL` (-8 pts), `MAJOR` (-3 pts), `MINOR` (-1 pt, capped per axis), `ADVISORY` (0 pts, human judgement), and `VERIFY` (0 pts, external check required).
_Avoid_: Priority, weight, level, grade

**Dedup Key**:
A canonical short topic slug attached to a Finding (e.g., `sample-size-insufficient`, `rescue-missing-pten`) so the scoring script deducts at most once when the same underlying defect surfaces on multiple Axes.
_Avoid_: Issue ID, tag, group

**Fatal Override**:
The rule that any `FATAL` Finding forces the overall risk rating to High Risk and caps the total score at `59 / 100`.
_Avoid_: Hard fail, auto-reject, red flag

**Score Ceiling**:
The deterministic severity-based cap applied by `score_review.py` so small issues never score lower than major or fatal flaws (`MINOR` total capped at `-10` → `90–100 Low Risk`; `1–2 MAJOR` or retracted paper cited as evidence → `≤84 Medium Risk`; `3–5 MAJOR` → `≤74 Medium Risk`; `≥6 MAJOR` or `≥1 FATAL` → `≤59 High Risk`).
_Avoid_: Penalty cap, artificial limit, hard clamp

**Axis Coverage**:
The explicit per-Axis execution status (`checked`, `partial`, or `not_checked`) passed into `score_review.py` so scoped/partial reviews never award full marks to skipped Axes or emit an overall 100-point total.
_Avoid_: Scope flag, completion bit

**QA Report**:
The final Simplified Chinese Word document (`<manuscript_stem>_同行评审质检报告.docx`) rendered by `export_docx.py` in a fixed editorial layout with zero internal/programmatic jargon, saved beside the Manuscript (or in the current workspace when uploaded as chat images) and paired with a compact chat summary.
_Avoid_: Review letter, feedback, evaluation, Markdown report
