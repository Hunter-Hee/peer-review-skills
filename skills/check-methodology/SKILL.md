---
name: check-methodology
description: Audit biomedical manuscript methodology, experimental design, statistical method selection, and ethics compliance for academic peer review. Use only when explicitly auditing manuscript methodology/ethics or invoked by /peer-review.
---

# Axis 1: Methodology & Ethics Audit

Evaluate **only** whether the study design, methods, statistical method selection, and ethics/welfare statements are sound and reproducible. Leave numerical data consistency to `check-data-integrity` and statistical result computation/interpretation to `check-results-claims`.

Consult `review-standards` for Severity definitions, Evidence Anchor rules, and the Article Type triage table.

## Process

1. **Load inputs**: Read `inventory.json`, Title/Abstract, Methods, Declarations/Ethics, and any unpacked Supplementary methods.
2. **Load Disclosed Domains**: Based on the assigned **Article Type**, read **only** the matching checklist(s) in `review-standards/domains/` (and `biomed-ethics.md` only when original human, animal, or cell work is present; skip ethics for pure public-database secondary studies).
3. **Audit every method and assay systematically**:
   - Check design validity, biological/clinical feasibility, target-expression plausibility, and claimed vs. actual study design (`A1.x` / `B1` / `C1`).
   - Check procedure logic, critical method completeness (primers, control sequences, antibodies + dilutions, drug doses, database URLs), and routine completeness (`A2.x` / `B2.x` / `C2.x`).
   - Check statistical method appropriateness for variable types, distributions, multi-group/repeated-measures design, and model validation (`A3.x` / `B3.x`). Apply all mandatory exemptions from the loaded Disclosed Domain.
   - Check every applicable ethics/welfare/cell-authentication item (`A4.x`) and quote 1–2 verbatim sentences as Evidence Anchor (or `"None"`).
4. **Emit Findings**: Follow the standardized Finding JSON schema in `review-standards` (`axis: "methodology"`, `rule_id`, `title`, 1-sentence Chinese `criterion`, `severity`, `dedup_key`, human-readable Chinese `location`, 1–3 complete verbatim sentences in `quote`, and Chinese `finding`).

## Completion Criterion

Every method subsection, statistical test mentioned in Methods, and applicable ethics checklist item is explicitly accounted for. End with:
- **Loaded Disclosed Domains**: exact filenames consulted (and any skipped with 1-sentence reason).
- **Ethics Summary (Chinese, 1–2 sentences)**: plain-language editorial summary of ethics compliance (no internal codes).
- **Findings JSON block**: standardized array of Findings for `"methodology"`.
