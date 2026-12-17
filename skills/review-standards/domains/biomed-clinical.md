# Disclosed Domain: Biomedical Clinical Research (`A1 Clinical` / `A3 Composite`)

Load only when Article Type is `A1 Clinical` or `A3 Composite`.

## Methodology & Design (`methodology` Axis)

- **`A1.2` Clinical feasibility & plausibility**: Flag treatment regimens, diagnostic criteria, or clinical workflows that contradict clinical reality (e.g., treating triple-negative breast cancer patients with HER2-targeted trastuzumab + pertuzumab). Severe contradiction → `FATAL`.
- **`A1.2-exempt` No rescue / no biological-replicate penalty**: Clinical studies cannot perform molecular rescue experiments, and individual patients are biological replicates — never penalize clinical studies for lacking rescue experiments or technical/biological replicate counts.
- **`A2.1` Procedure logic & title-abstract consistency**: Check clinical workflow sequence, inclusion/exclusion coherence, drug dosing/route plausibility, control-group validity, and whether the title matches the actual study objective and population. Errors → `MAJOR`.
- **`A2.2` Critical method completeness**: Must specify key intervention protocols (drug, dose, schedule), surgical/anesthesia procedures if applicable, and working URLs for any public database used (verify URL plausibility). Missing critical item → `MAJOR`.
- **`A2.3` Routine method completeness**: Missing non-critical procedural details that still allow basic comprehension (e.g., blood draw handling before ELISA) → `MINOR`.
- **`A2.4` Quantification method stated**: Verify each measured endpoint has a brief quantification description (record omissions as `ADVISORY`, 0 pts).
- **`A2.5` Claimed vs. actual study design**: Verify the Manuscript matches its claimed design. Specifically, a **pilot study** must test feasibility of methods/procedures for a larger study — a small-sample study testing efficacy alone is not a pilot study (`MAJOR`).
- **`A3.1–A3.4` Statistical method appropriateness**:
  - Match test to variable type and distribution (continuous: normality check → parametric vs. non-parametric; categorical: chi-square vs. Fisher exact; correlation: Pearson vs. Spearman; survival: Kaplan-Meier + Log-rank, Cox regression).
  - Multi-group comparisons require ANOVA/Kruskal-Wallis + appropriate post-hoc tests; ≥3 repeated timepoints on the **same subjects** require repeated-measures ANOVA, GEE, or mixed-effects models (not independent-sample tests). When the text does not clearly specify whether longitudinal clinical timepoints come from the same subjects, tag `VERIFY` (ask authors to confirm before penalizing as `MAJOR`).
  - Regression / prediction models (Logistic, Cox, LASSO, nomogram, ML): check variable selection, events-per-variable overfitting risk, multicollinearity, and **validation** (bootstrap/cross-validation for small samples; train/test split or external validation for larger samples). Reporting training-set metrics with zero validation → `MAJOR`.
  - Statistical software + version, significance threshold, and summary format (`mean ± SD` vs. `median [IQR]`) must be stated and consistent with Results (`MINOR` if omitted, `MAJOR` if contradictory).

## Results & Claims (`results-claims` Axis)

- **`R1.1` Statistical reporting completeness**: Verify required statistics are reported where applicable (sample size, test stat, p-value; OR/HR/95% CI only when regression is actually performed; case reports do not require inferential statistics). Missing required item → `MINOR`.
- **`R1.2` Statistical value correctness**: Check all reported n, p, t, Z, χ², F, OR, HR, and 95% CI values for internal arithmetic/logical contradictions (e.g., OR outside its 95% CI, p < 0.05 while 95% CI crosses 1.0) using Python. Contradiction → `MAJOR`.
- **`R1.3` Endpoint completeness**: Every primary/secondary outcome predefined in Methods must be reported in Results (`MINOR` per omitted secondary outcome; `MAJOR` if a primary endpoint disappears).
- **`R1.4` Claim-to-evidence alignment**: Flag causal language applied to observational/correlational data, conclusions exceeding the evidence, or contradictions between Results and Discussion (`MAJOR`).

## Mandatory Anti-Over-Penalization Guardrails (Exemptions)

Do **not** deduct points for the following unless they demonstrably invalidate the primary conclusion (record as `ADVISORY` only if genuinely helpful):
1. **Multiple-testing correction**: Do not require FDR/Bonferroni for small-scale routine group comparisons; require it only for high-throughput omics, large marker screens, or heavy multiple hypothesis testing.
2. **Displaying normality test outputs**: If Methods state normality was checked to choose parametric vs. non-parametric tests, do not penalize for not printing Shapiro-Wilk p-values.
3. **Effect sizes / 95% CI on basic tests**: For routine t-tests / ANOVA where group trends, `mean ± SD` (or `median [IQR]`), test stat, and p-value are clear, do not penalize for omitting Cohen's d / fold-change / 95% CI.
4. **Covariate adjustment**: Do not demand multivariable adjustment or propensity matching when baseline characteristics are balanced and the question is a simple group comparison; require it only when key confounders are imbalanced and affect the primary outcome.
5. **Formal sample-size calculation**: Prioritize sample-size justification for RCTs and confirmatory primary-endpoint clinical studies; do not penalize exploratory, retrospective, or mechanistic studies for lacking formal power calculations.
