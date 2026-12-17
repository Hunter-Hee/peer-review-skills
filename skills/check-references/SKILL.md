---
name: check-references
description: Audit biomedical manuscript references for structural integrity, retractions (via CrossRef/PubMed), misattribution, and missing citations for academic peer review. Use only when explicitly auditing manuscript references or invoked by /peer-review.
---

# Axis 4: Reference Integrity & Misattribution Audit

Audit all in-text citations and the reference list. This Axis is **record-only (0 score deduction)**, except that any **retracted reference** must be flagged with `"is_retracted_ref": true` so `/peer-review` highlights it at the top of the QA Report.

Consult `review-standards` for Evidence Anchor rules.

## Process

1. **Run the deterministic + online audit script (mandatory)**:
   Execute `audit_references.py <work_dir>/manuscript.md` using the script path passed by `/peer-review` (or `../peer-review/scripts/audit_references.py` relative to this skill directory when invoked standalone), with online verification enabled by default (never pass `--offline` unless the environment has no network). Read the generated `reference_audit.json`.
2. **Report all deterministic structural defects** from `structural_audit`:
   - `missing_in_reference_list`: cited in text but absent from the reference list (`MAJOR` severity tag for visibility, 0 deduction).
   - `uncited_in_text`: listed in References but never cited (`MINOR`).
   - `out_of_order_first_appearance`: first appearance not strictly sequential (`MINOR`).
   - `duplicate_references`: same DOI or duplicate entry (`MINOR`).
3. **Report all retraction & reliability alerts** from `retracted_alerts`, `notice_alerts`, and `online_counts`:
   - Report exact verification coverage from `online_counts` (verified, failed, unattempted, abstracts fetched) in plain Chinese — never claim full verification when `failed > 0` or `unattempted > 0`.
   - Distinguish **retracted original papers** (`publication_status: "retracted_publication"`, set `"is_retracted_ref": true`; if the Manuscript is explicitly discussing the retraction event itself rather than relying on its results, also set `"is_discussing_retraction_only": true`) from **retraction notices** (`retraction_notice`) and **Expressions of Concern** (`expression_of_concern`, from `notice_alerts`, tag `VERIFY` / `ADVISORY` without mislabeling as a retracted study).
   - Flag preprints that already have a formal published version, or clearly outdated clinical guidelines/epidemiological stats when newer editions exist (`ADVISORY`).
   - Flag abnormal self-citation or single-journal/single-author clustering (`ADVISORY`).
4. **Audit misattribution (`误引`) using fetched PubMed abstracts**:
   - Compare in-text claims (at each `cited_in_pids`) against `matched_title` and fetched `abstract` in `reference_audit.json`.
   - Prioritize core mechanistic claims, epidemiological statistics, clinical guidelines, and diagnostic/grading criteria.
   - Clear mismatch in population, study design, direction of effect, or author-citation pairing → quote the Manuscript sentence, `Ref [N]`, and what the cited abstract actually supports (`MAJOR`).
   - If the abstract/title is insufficient (or `online_status` is offline) to settle a suspicious claim, mark `VERIFY` — never guess full-text content.
5. **Audit missing citations (`漏引`)**:
   - Scan Introduction, Methods, and Discussion for external epidemiological figures, prior findings, mechanistic assertions, diagnostic criteria, guidelines, scales, or reused/adapted figures lacking a citation.
   - Check multi-study phrasing ("several studies", "previous reports") to confirm multiple studies are actually cited.
   - Exempt established common knowledge, the Manuscript's own results, and clearly labeled author hypotheses (unless resting on an uncited prior premise).

## Completion Criterion

`reference_audit.json` has been generated and inspected, all structural defects and retraction alerts are reported, and key claims have been checked against fetched abstracts. End with:
- **Editorial Reference Summary (Chinese, 1–2 sentences)**: total references verified, structural status, and retraction status in plain Chinese (no internal variable names).
- **Findings JSON block**: standardized array of Findings following `review-standards` (`axis: "references"`, `rule_id`, `title`, 1-sentence Chinese `criterion`, `severity`, `dedup_key`, natural Chinese `location`, 1–3 complete verbatim sentences in `quote`, Chinese `finding`, `is_retracted_ref`).
