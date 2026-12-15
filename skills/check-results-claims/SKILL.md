---
name: check-results-claims
description: Audit biomedical manuscript statistical reporting, numerical test correctness, endpoint completeness, and claim-to-evidence alignment (overclaiming) for academic peer review. Use only when explicitly auditing manuscript results/claims or invoked by /peer-review.
---

# Axis 3: Statistical Results & Claim-Evidence Audit

Evaluate **only** whether reported statistical results and evidence syntheses are complete, numerically valid, aligned with predefined Methods endpoints, and honestly interpreted without overclaiming. Leave statistical method *selection* to `check-methodology` (if a cross-cutting method choice flaw surfaces, note it with the same `dedup_key` so `score_review.py` prevents double deduction).

Consult `review-standards` for Severity definitions, Evidence Anchor rules, and the Article Type triage table.

## Process

1. **Lock scope from Audit Inventory**: Read `inventory.json`, Abstract, Methods (outcomes/endpoints only), Results, Discussion, Conclusions, and all `tables/`. Record the exact count of Tables, Figures, and Supplementary files to be audited.
2. **Load Disclosed Domain**: Read the Results & Claims section (and Mandatory Exemptions) of the matching `review-standards/domains/*.md` file(s) for the Manuscript's **Article Type** (`A1`/`A2`/`A3`/`B1`/`B2`/`C`).
3. **Run Python verification**: For every reported test statistic, p-value, OR/HR + 95% CI, Forest Plot pooled estimate, or subgroup comparison that can be cross-checked numerically, verify with **Python** (never mental math).
4. **Audit against the loaded Disclosed Domain rules**:
   - Statistical/result reporting completeness (`R1.1` / `R2.1` / `R3.1` / `R4.1` / `R5.1`).
   - Numerical and logical correctness of statistical results (`R1.2` / `R2.2` / `R4.2`).
   - Predefined endpoint/assay completeness from Methods to Results (`R1.3` / `R2.6`).
   - Figure-legend and significance-claim completeness (`R2.3` / `R2.4`).
   - **Claim-to-evidence alignment / Overclaiming** (`R1.4` / `R2.5` / `R3.3` / `R5.3`): causal inversion on observational data, animal/cell results extrapolated to clinical efficacy, bioinformatics framed as proven mechanism, non-significant results described as significant, or conclusions exceeding the data.
   - Respect all **Mandatory Anti-Over-Penalization Guardrails** in `biomed-clinical.md` and `biomed-basic.md`.

## Completion Criterion

Every Table, Figure, and predefined Methods endpoint in `inventory.json` is explicitly accounted for. End with:
- **Coverage Checklist**: exact list of Tables, Figures, and Supplementary items verified (unlisted items count as incomplete).
- **Findings JSON block**: standardized array of Findings following `review-standards` (`axis: "results-claims"`, `rule_id`, `title`, 1-sentence Chinese `criterion`, `severity`, `dedup_key`, natural Chinese `location`, 1–3 complete verbatim sentences in `quote`, Chinese `finding`).
