---
name: check-data-integrity
description: Audit biomedical manuscript data reliability, cross-section consistency, arithmetic accuracy, and figure-table alignment for academic peer review. Use only when explicitly auditing manuscript data integrity or invoked by /peer-review.
---

# Axis 2: Data Reliability & Consistency Audit

Evaluate **only** whether the data itself is plausible, internally consistent across all sections/tables/figures/supplementary files, and free of arithmetic or visual integrity defects. Leave statistical method choice to `check-methodology` and statistical test calculation/claim overclaiming to `check-results-claims`.

Consult `review-standards` for Severity definitions and Evidence Anchor rules.

## Process

1. **Lock scope from Audit Inventory**: Read `inventory.json` and list every Table, Figure, embedded image (`images/`), and provided Supplementary file. Every listed item must be checked.
2. **Run all 10 data-integrity checks across Abstract, Results, Tables, Figures, Legends, Discussion, and Supplementary**:
   - **`D1` Plausibility / fabrication suspicion**: Values outside physiological, biological, or disease-specific bounds, or contradicting known experimental laws (`FATAL` if impossible/clearly fabricated; `MAJOR` if severe anomaly).
   - **`D2` Trend & distribution plausibility**: Contradictory directions across linked indicators, implausible effect magnitudes, or heavily skewed/wide-range continuous variables reported as `mean ± SD` (`MAJOR`).
   - **`D3` Cross-section data consistency**: Before flagging a mismatch, verify whether both numbers refer to the **same analysis population, timepoint, unit, and denominator** (e.g., enrolled cohort `n=100` vs. follow-up completed `n=90`). Numbers for the exact same population and variable must match across Abstract, Results, Tables, Figures, Legends, Discussion, and Supplementary (`MAJOR` for substantive mismatch or unexplained denominator shift; `MINOR` for trivial rounding). Do not penalize when Methods clearly justify two distinct analysis populations.
   - **`D4` Figure-table-text consistency**: Inspect unpacked images in `images/` visually via `read_file` alongside their captions and Results prose. Verify panel labels, axis titles, group trends, and table-vs-prose values match (`MAJOR` per mismatch).
   - **`D5` Arithmetic & logical hierarchy**: Run **Python** (never mental math) to verify percentages (`n/N`), row/column totals, and subset constraints (e.g., `CD4+ T + CD8+ T` cannot exceed total `CD3+ T`) (`MAJOR` per error).
   - **`D6` Visual & image anomalies**: While inspecting `images/`, check captions for declared shared controls first. Flag obvious duplicate panels across distinct experimental groups, mismatched representative images, or clear splice/reuse signs: confirmed high-resolution panel reuse across unrelated groups → `FATAL` (or `MAJOR` if probable mix-up); when image resolution is too low to confirm or suspicion requires raw/pixel-level verification, record objective visual observations and panel labels as `VERIFY` (requesting original uncropped/high-resolution images — never allege misconduct without confirmed evidence).
   - **`D7` Suspicious data homogeneity**: Identical values across independent assays, abnormally uniform variance/SDs, or overly idealized patterns. Proven impossibility → `FATAL`; unconfirmed suspicion → `ADVISORY`.
   - **`D8` Unit standardization**: Wrong units → `MINOR`; inconsistent units that are mathematically equivalent after conversion → `ADVISORY` (0 pts).
   - **`D9` Quality-appraisal consistency (SR/Meta only)**: Verify literature quality/RoB scores align with the reported characteristics of the included studies (`MINOR` / `MAJOR`).
   - **`D10` Superscript & symbol annotations**: Check every `*`, `#`, `^`, `†` in Tables and Figures has a clear legend definition and matches the referenced groups/comparisons (`MINOR`). For `B2 Meta-analysis`, also check `D10-meta` completeness from `biomed-sr-meta.md`.
3. **Avoid double-tagging**: If one defect matches multiple `D*` categories, record it once under the most direct category with a clear `dedup_key`.

## Completion Criterion

Every Table, Figure, and embedded image in `inventory.json` is accounted for. End with:
- **Coverage Checklist**: exact list of Tables, Figures/Images, and Supplementary files checked (plus any mentioned in text but not provided).
- **Findings JSON block**: standardized array of Findings following `review-standards` (`axis: "data-integrity"`, `rule_id`, `title`, 1-sentence Chinese `criterion`, `severity`, `dedup_key`, natural Chinese `location`, 1–3 complete verbatim sentences in `quote`, Chinese `finding`).
