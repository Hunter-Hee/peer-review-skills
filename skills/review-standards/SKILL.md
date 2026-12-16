---
name: review-standards
description: Shared vocabulary, severity scale, evidence-anchor rules, and disclosed biomedical checklists for academic peer-review QA. Use only when running a peer-review audit or invoked by another review skill.
---

# Peer-Review QA Standards

Shared reference consulted by `/peer-review` and every `check-*` Axis skill. Every rule here applies across all Axes; load a **Disclosed Domain** file below only when triage matches its branch.

## Severity Scale

Assign every **Finding** exactly one **Severity** (never compute numerical scores inside an Axis; `score_review.py` computes the 100-point total):

- **`FATAL`** (-8 pts, triggers **Fatal Override** → High Risk): Fundamental flaw that invalidates the study or cannot be repaired by text edits (e.g., wrong biological model for the disease, inverted rescue direction, fabricated/impossible data, missing mandatory clinical/animal ethics approval).
- **`MAJOR`** (-3 pts, capped at -9 per `rule_id`): Substantive methodological error, missing critical reproducibility detail, statistical computation error, or clear overclaiming / causal inversion.
- **`MINOR`** (-1 pt, capped at -5 per Axis): Routine omission, non-critical reporting gap, minor table/caption symbol lapse, or inconsistent unit (where equivalent upon conversion, use `ADVISORY`).
- **`ADVISORY`** (0 pts): Judgement call, suspicious pattern without proof, or required editorial check (e.g., missing Helsinki/ARRIVE citation, borderline data homogeneity).
- **`VERIFY`** (0 pts): Cannot be settled from the Manuscript and available tools (e.g., paywalled cited full text, unprovided Supplementary Material, offline API failure).

## Evidence Anchor & Finding Schema Discipline

- **Every Finding must carry a human-readable `location` and 1–3 complete verbatim sentences in `quote`**:
  - Write `location` in natural Chinese (e.g., `第 159–167 行（方法部分）`, `方法部分第 3 段`, `第 11 页 Table 1`, `参考文献 [34]`) — never use cryptic codes like `[P042]` or `[L159–167]` in `location`.
  - Quote **1–3 complete English sentences** in `quote` (enough surrounding context for an editor to verify the defect at a glance, without pasting multi-paragraph walls of text). When referencing table data, summarize the key row/column figures in natural prose — never paste raw Markdown `| ... |` pipe syntax into `quote`. Unanchored Findings are invalid.
- **Every Finding must include a readable Chinese `criterion`**: Distill the exact matched rule from the loaded Disclosed Domain into **one concise Simplified Chinese sentence** stating the editorial standard (never dump raw English rule prose or expose internal rule codes like `A3.3`/`D5` to editors).
- **Assign a `dedup_key`** (internal only, never shown to editors): a short lowercase slug naming the underlying defect (e.g., `sample-size-insufficient`, `rescue-missing-pten`) so `score_review.py` deducts at most once if the same defect surfaces on two Axes.
- **Unprovided Supplementary Material**: When the Manuscript cites `Supplementary Table/Figure S*` and `inventory.json` shows `supplementary_files_provided` is empty, record `VERIFY` (0 pts) rather than penalizing the authors for an omission.
- **No mental math**: Verify all percentages, totals, OR/CI bounds, and test statistics using Python.
- **Non-applicable items**: When an Article Type legitimately lacks an element (e.g., theoretical review has no wet-lab methods), skip that check and state a 1-sentence reason; never penalize.

### Standardized Finding JSON Fields (for `score_review.py` & `export_docx.py`)

Every `check-*` Axis returns a JSON array where each Finding has:
- `axis`: `"methodology"` | `"data-integrity"` | `"results-claims"` | `"references"`
- `rule_id`: internal rule code for scoring caps only (e.g., `"A3.3"`, `"D5"`, `"R1.2"`, `"REF-MISATTR"`)
- `title`: concise Chinese problem title (e.g., `"预测模型与截断值缺乏验证"`)
- `criterion`: 1-sentence Simplified Chinese judgment standard faithful to the matched domain rule
- `severity`: `"FATAL"` | `"MAJOR"` | `"MINOR"` | `"ADVISORY"` | `"VERIFY"`
- `dedup_key`: internal lowercase deduplication slug
- `location`: natural Chinese location (`方法部分第 3 段`, `第 159–167 行（方法部分）`, `Table 1`, `参考文献 [34]`)
- `quote`: 1–3 complete verbatim sentences from the Manuscript
- `finding`: concise Chinese explanation of the defect
- `is_retracted_ref`: boolean (required on `references` axis; `true` only for retracted / expression-of-concern citations)

## Article Type Triage & Disclosed Domains

Classify the Manuscript into exactly one **Article Type**, then load **only** the matching Disclosed Domain files:

| Article Type | Definition & Boundary | Load Disclosed Domain(s) |
|---|---|---|
| **`A1 Clinical`** | Original data on humans: patients, cohorts, healthy volunteers, clinical samples/imaging/EHR, or public clinical/epidemiological databases (SEER, NHANES, UK Biobank, MIMIC). | [biomed-clinical.md](domains/biomed-clinical.md) + [biomed-ethics.md](domains/biomed-ethics.md) *(skip ethics for pure public-database secondary studies)* |
| **`A2 Basic`** | Original laboratory data: cell lines/primary cells, animal models, organoids, microbes, plants, or human-sample omics/bioinformatics databases (TCGA, GEO, GTEx). | [biomed-basic.md](domains/biomed-basic.md) + [biomed-ethics.md](domains/biomed-ethics.md) *(skip ethics for pure public-database secondary studies)* |
| **`A3 Composite`** | Combines clinical + basic (e.g., clinical + animal, clinical + cell + animal, or public database + wet-lab validation). State the exact combination. | [biomed-clinical.md](domains/biomed-clinical.md) + [biomed-basic.md](domains/biomed-basic.md) + [biomed-ethics.md](domains/biomed-ethics.md) |
| **`B1 Systematic Review`** | Systematic literature search, PRISMA flow, screening, and quality appraisal (NOS, ROB2, QUADAS-2, AMSTAR 2) with **qualitative synthesis only** (no pooled effect size / Forest Plot / I²). | [biomed-sr-meta.md](domains/biomed-sr-meta.md) *(SR sections only)* |
| **`B2 Meta-analysis`** | Systematic search + **quantitative pooling** (Forest Plot, pooled OR/RR/HR/SMD/MD/WMD, I², fixed/random-effects model, sensitivity/subgroup analysis). Any quantitative pooling classifies as `B2`. | [biomed-sr-meta.md](domains/biomed-sr-meta.md) *(SR + Meta sections)* |
| **`C Review`** | Narrative Review, Scoping Review, or theoretical review summarizing progress/mechanisms without systematic quantitative synthesis. **Watch-out**: some Scoping/Narrative Reviews include a literature search strategy — read the full text before classifying; never auto-classify as `B1` solely because a search strategy appears. | [biomed-review.md](domains/biomed-review.md) |

*(Extensibility: when non-biomedical disciplines are added later, place new domain checklists in `domains/` and add their triage branch to this table.)*
