# Disclosed Domain: Biomedical Basic / Laboratory Research (`A2 Basic` / `A3 Composite`)

Load only when Article Type is `A2 Basic` or `A3 Composite`.

## Methodology & Design (`methodology` Axis)

- **`A1.1` Mechanistic & rescue validation**:
  - When the Manuscript asserts a **direct causal targeting/mediation claim** (e.g., `miR-21` targets `PTEN` to regulate `PI3K/AKT`), a **rescue experiment** is required. If `PTEN` is rescued (as an established upstream node of `PI3K/AKT`), do not penalize for not additionally rescuing `PI3K/AKT`; if no `PTEN` rescue is done for a core causal claim → `FATAL` (or `MAJOR` if secondary claim). If the Manuscript frames the finding strictly as **exploratory or associative** without claiming proven causal mediation, do **not** penalize `FATAL` for lacking a fixed rescue experiment — recommend keeping conclusions aligned with the evidence instead.
  - If the claim targets a pathway directly (`miR-21` regulates `PI3K/AKT`), rescue against at least one key pathway regulator (`PI3K` or `AKT`) suffices.
  - **Rescue direction must oppose the primary manipulation**: e.g., if `miR-21` overexpression activates `PI3K/AKT`, rescue must *inhibit/knock down* `PI3K/AKT` on top of `miR-21` overexpression — activating both in the same direction → `FATAL`.
- **`A1.2` Biological model validity**: Check whether the cell line or animal model can actually represent the target disease. Clear mismatch (e.g., NIH-3T3 mouse embryonic fibroblasts used to model human silicosis instead of pulmonary fibroblasts/alveolar epithelial/macrophage models; studying drug resistance without establishing a resistant cell line) → `FATAL`.
- **`A1.3` Target-molecule expression match**: Verify whether the key target molecule is plausibly expressed in the claimed species, tissue, and cell type under the stated experimental conditions.
  - Watch for attributing bulk tissue expression to a specific cell type, inferring protein expression solely from mRNA, or inferring endogenous expression from exogenous overexpression.
  - If reliable evidence indicates the molecule is normally absent, below detection, or expressed mainly in contaminating cell types, check whether the authors provide direct cell-specific evidence under the exact disease/stimulus condition. If unsupported and central to the core mechanism → `MAJOR` (or `FATAL` if core mechanism collapses); if unconfirmed in literature/databases, tag `VERIFY`.
- **`A1.4` Experimental feasibility**: Flag physically or biologically impossible assays (e.g., claiming RT-qPCR measures protein phosphorylation; dewaxing sections with distilled water; culturing cells at 4 °C in a 5% CO₂ incubator; fixing cells *before* Annexin V apoptosis staining; using total-protein ELISA to measure phosphorylation activation instead of WB p-Drp1/Drp1) → `MAJOR` (or `FATAL` if core assay).
- **`A1.2-exempt` Animal individuals**: Individual animals are biological replicates — do not penalize animal studies merely for not repeating "biological replicates" wording.
- **`A2.2` Critical method completeness**: Must list PCR primer sequences (including housekeeping/internal control), siRNA/shRNA/CRISPR target sequences + negative control sequence, antibodies (primary, housekeeping, secondary) with dilution/concentration, animal model establishment + validation criteria, and public database URLs (TCGA/GEO/GTEx). Missing critical item → `MAJOR`.
- **`A2.3` Routine method completeness**: Missing non-critical prep details (e.g., blood draw handling before ELISA, routine flow-cytometry gating prep that does not impair comprehension) → `MINOR`.
- **`A3.2` Repeated-measures vs. independent timepoints**: In cell and animal time-course experiments (`0 h, 3 h, 6 h, 12 h`), different samples are often sacrificed/harvested at each timepoint (independent, not repeated measures). If uncertain: **do not deduct in cell experiments**; in animal experiments, record `ADVISORY` asking the editor to confirm whether samples are independent or longitudinal.
- **`A3.3` Bioinformatics / ML models**: Any diagnostic/prognostic model built from TCGA/GEO/omits must include internal (bootstrap/CV) or external validation. Training-only performance → `MAJOR`.

## Results & Claims (`results-claims` Axis)

- **`R2.1` Quantitative plot & dispersion completeness**: Quantitative assays (WB densitometry, qPCR, IF/IHC quantification, Flow cytometry, colony formation, scratch/Transwell, ELISA) with statistical testing must show summary plots with dispersion (SD, SEM, error bars, or box/scatter). Purely qualitative representative images without statistics are exempt. Missing plot/dispersion → `MINOR`.
- **`R2.2` Statistical value & trend consistency**: Check n, mean/median, SD/SEM, p/t/F values across text, tables, and figures. When exact numeric values are omitted in basic plots, verify directional trends match the text; do not penalize basic experiments merely for omitting raw test-statistic numbers (`MAJOR` for contradictions).
- **`R2.3` Figure legend completeness**: Flag as `MINOR` (once per category): (1) undefined statistical symbols; (2) missing sample size `n` or replicate definition; (3) mismatch between legend symbols and figure markers; (4) significance markers without specifying which groups are compared.
- **`R2.4` Unsupported significance claims**: Text states "significantly increased/decreased" with **no p-value, statistical marker, or legend explanation anywhere** → `MAJOR`.
- **`R2.5` Claim-to-evidence alignment (Overclaiming)**: Flag as `MAJOR`:
  - Correlation framed as causation;
  - Animal or cell findings extrapolated directly to clinical therapeutic efficacy;
  - Pure bioinformatics/enrichment analysis stated as proven biological mechanism;
  - Weak correlation described as strong;
  - Statistically non-significant differences described as "significant" changes.
- **`R2.6` Method-to-Result completeness**: Every major assay and key indicator described in Methods must appear in Results (`MAJOR` if a key validation assay is missing).
