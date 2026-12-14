# Disclosed Domain: Systematic Review & Meta-analysis (`B1` / `B2`)

Load when Article Type is `B1 Systematic Review` (apply SR sections only) or `B2 Meta-analysis` (apply SR + Meta sections).

## Methodology (`methodology` Axis)

### Systematic Review (`B1` & `B2`)
- **`B1` Question & eligibility alignment**: Research question (e.g., PICO) must be explicit; inclusion/exclusion criteria must match the question and included studies (`FATAL` if fundamentally misaligned, `MAJOR` if partial).
- **`B2.1` Search & screening validity**:
  - Database coverage must fit the topic; searching only a single database without justification → `MAJOR`.
  - Search strategy, keywords/MeSH, and Boolean operators must match the question.
  - PRISMA flow diagram counts, screening text, and final included-study count must match mathematically (verify with Python; mismatch → `MAJOR`).
- **`B2.2` Critical SR method completeness**: Must report (1) database names + last search date, (2) full search strategy for at least one database, (3) explicit inclusion/exclusion criteria, (4) extracted data items & method, (5) quality/risk-of-bias tool **matched to study design** (`RCT → ROB2`, `Cohort/Case-control → NOS`, `Diagnostic → QUADAS-2`, `Non-randomized intervention → ROBINS-I`, `Systematic Review → AMSTAR 2`; mismatched tool → `MAJOR`), and (6) independent dual screening/extraction + conflict resolution. Missing critical item → `MAJOR`.
- **`B2.3` Routine SR completeness**: Missing baseline study-characteristics table, language/date restrictions, or missing-data handling strategy → `MINOR`.

### Meta-analysis (`B2` only)
- **`B3.1` Effect size & statistical model**: Effect measure (`OR`, `RR`, `HR`, `MD`, `SMD`, `WMD`) must match outcome data type; fixed- vs. random-effects choice must respect heterogeneity (using fixed-effects under high heterogeneity without justification → `MAJOR`); heterogeneity metrics (`I²`, Q test) and software must be valid.
- **`B3.2` Meta critical completeness & poolability**: Must report effect-size calculation, heterogeneity method, model-selection basis, publication-bias assessment (when applicable), sensitivity analysis, and subgroup/meta-regression criteria. **Pooling clinically/methodologically incompatible studies** (major differences in population, intervention, control, or outcome) → `FATAL` or `MAJOR`.

## Data & Results (`data-integrity` & `results-claims` Axes)

- **`D10` Meta data completeness**: Check that `n` included vs. `n` pooled, Forest Plot, pooled estimates + 95% CI, `I²`/Q, Funnel Plot (if bias assessed), sensitivity analysis, and subgroup/meta-regression results are all present (`MAJOR` if core pooled estimate/Forest Plot missing).
- **`R3.1–R3.2` Evidence synthesis integrity**: Every included study's characteristics, outcomes, and quality/RoB scores must be reported and logically synthesized (not merely listed one-by-one without synthesis; `MAJOR`).
- **`R3.3` Interpretation & overclaiming**: Flag causal claims from observational pooled data, single-study findings framed as consensus, low-certainty evidence stated as definitive, unexplained conflicting results, or ignored contradictory evidence (`MAJOR`).
- **`R4.1–R4.2` Meta statistical consistency (`B2` only)**: Cross-check Forest Plot numbers against text, verify effect size / 95% CI / significance consistency using Python, verify `I²` matches text, and confirm sensitivity/subgroup results align with conclusions (`MAJOR` per contradiction).
