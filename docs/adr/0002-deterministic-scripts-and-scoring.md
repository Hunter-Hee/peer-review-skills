---
status: accepted
---

# Deterministic Scripts for Unpacking, Reference Verification, and 100-Point Scoring

LLMs hallucinate arithmetic, lose track of cross-axis deduction caps, misread raw `.docx` XML structures, and fabricate literature status when asked to check retractions without tools. We therefore move four deterministic jobs into zero-dependency Python 3 scripts bundled under `skills/peer-review/scripts/`: (1) `.docx` unpacking into numbered paragraphs, tables, images, and an Audit Inventory (with mandatory user confirmation when a folder contains multiple files); (2) reference structural auditing across paragraphs/tables plus live CrossRef/PubMed API verification distinguishing retracted papers, retraction notices, and Expressions of Concern; (3) Python arithmetic verification; and (4) 100-point scoring (`35 + 35 + 30`, `FATAL -8 / MAJOR -3 / MINOR -1`, cross-axis deduplication, `-10` total MINOR cap, severity-based **Score Ceiling** aligning `90–100 Low / 60–89 Medium / 0–59 High`, and explicit **Axis Coverage** so partial checks never award full marks to skipped Axes).

## Considered Options

- **Pure-prompt scoring and JSON output (legacy 23-page prompt)**: Forces the model to do mental math and maintain global deduplication while reasoning, degrading defect detection and producing arithmetic errors.
- **Drop 100-point scoring completely**: Cleaner conceptually, but internal editorial workflows rely on a 100-point scale for quick comparison across manuscripts.

## Consequences

- Models focus exclusively on domain reasoning, visual inspection, and Evidence Anchors.
- Scoring is 100% reproducible, enforces caps and cross-axis deduplication automatically, and pairs the numeric score with a Fatal Override so high scores never hide fatal flaws.
- Zero third-party Python packages are required (`zipfile`, `xml.etree.ElementTree`, `urllib`, `json` only), ensuring portability across Windows, macOS, and Linux.
