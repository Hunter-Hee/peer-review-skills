# Disclosed Domain: Biomedical Ethics, Animal Welfare & Cell Authentication

Load **only** when Article Type is `A1 Clinical`, `A2 Basic`, or `A3 Composite` **and** the study involves original human, animal, or cell work. **Skip entirely** for pure secondary analyses of public databases (TCGA, GEO, SEER, NHANES, UK Biobank, MIMIC) with no new clinical/animal/cell experiments.

For composite studies, audit **every** applicable checklist below. For each item, quote 1–2 verbatim sentences as Evidence Anchor, or mark `"None"` if absent.

## Pre-Check Distinctions

1. **Commercial vs. Self-Isolated Cells**:
   - *Commercial cell lines* (purchased primary or immortalized lines) → audit Cell checklist only (no human/animal ethics approval required).
   - *Self-isolated cells* (extracted by authors from human/animal tissues or fluids) → audit **both** Cell checklist **and** the corresponding Human or Animal ethics checklist.
2. **Clinical Trial vs. Non-Trial Clinical Study**:
   - *Clinical Trial* must satisfy all three: (1) prospective, (2) interventional assignment of human participants to health-related interventions, (3) evaluates effects on human health outcomes.
   - Any human study failing one or more criteria is a *Non-Trial Clinical Study*.

## Checklist 1 — Clinical Trial (`A4.1`)

All four are mandatory (no waiver allowed), but distinguish **reporting omission** from **confirmed non-compliance**:
- **(a) Declaration of Helsinki**: Must be stated. Missing → `ADVISORY` (0 pts, list missing item).
- **(b) Ethics approval (committee name + approval number)**: Check main text, declarations, and any provided supplementary certificates. Confirmed lack of ethics approval or approval date contradicting study timeline → `FATAL`; ethics approval stated in text (or certificate attached) but committee name or approval number omitted in text → `MAJOR` (or `VERIFY` if certificate is pending confirmation).
- **(c) Informed consent**: Confirmed absence of informed consent → `FATAL`; statement omitted in text without clear contradiction → `MAJOR` (flag for author confirmation/addition).
- **(d) Clinical trial registration number**: Check both presence and timing (prospective registration before first participant enrollment). Confirmed retrospective/unregistered prospective RCT → `FATAL`; registered but number omitted in text or registration timing/primary-outcome consistency unverifiable → `MAJOR` / `VERIFY`.

## Checklist 2 — Non-Trial Clinical Study (`A4.2`)

- **(a) Declaration of Helsinki**: Missing → `ADVISORY` (0 pts, list missing item).
- **(b) Ethics approval + Informed consent**: Requires committee name + approval number. If ethics approval or consent is waived, the Manuscript must state the waiver reason; evaluate plausibility (reasonable waivers include retrospective studies with no extra burden, de-identified privacy-protected records, public-interest non-commercial research, or prior admission broad research consent). Confirmed missing approval/consent with no valid waiver (or timeline contradiction) → `FATAL`; stated as approved/waived but missing approval number or incomplete details → `MAJOR` (or `VERIFY` when supplementary documentation is needed).

## Checklist 3 — Animal Research (`A4.3`)

- **(a) ARRIVE or recognized animal guideline statement**: Missing → `ADVISORY` (0 pts, list missing item).
- **(b) Animal ethics approval (committee + approval number)**: Mandatory, no waiver. Missing → `FATAL`; missing approval number only → `MAJOR`.
- **(c) Anesthesia & Euthanasia protocol**: Must clearly state agents, routes, and doses, and **must not conflate anesthesia with euthanasia**. Check against prohibited/restricted agents:
  1. **Chloral hydrate / Chloroform**: Generally prohibited. *Chloral hydrate exception*: acceptable in large animals (pig, dog, human), **prohibited in small animals (mouse, rat, rabbit)** → `MAJOR` (or `FATAL` if survival surgery without analgesia).
  2. **Esketamine / Ketamine**: Controversial standalone status → if used alone, flag `ADVISORY` for human editorial review (normally combined with xylazine/diazepam).
  3. **Diethyl ether**: Prohibited for anesthesia and euthanasia (per AVMA 2020) → `MAJOR`.
  4. **Tribromoethanol (Avertin)**: **Prohibited for survival surgery** (`MAJOR`). Acceptable for non-survival procedures at recommended doses: mouse `125–300 mg/kg`, rat `300 mg/kg` (or up to `400 mg/kg` if matching a specific commercial reagent spec such as Nanjing Aibei 1.25% / 20 mg/mL). Out-of-range dose without reagent justification → `MAJOR`.
  5. **Pentobarbital sodium**: **Strictly prohibited for mouse/rat survival surgery and laparotomy** due to poor analgesia (`MAJOR`, unless paired with explicit multimodal analgesia → `ADVISORY`). Acceptable for euthanasia (`100–200 mg/kg IP` in mice/rats).

## Checklist 4 — Cell Research (`A4.4`)

All items below are `ADVISORY` (0 pts, record exact status + Evidence Anchor; never deduct):
- **(a) Mycoplasma testing**: Required for both commercial and self-isolated cells.
- **(b) Cell authentication / purity**: Commercial human cell lines require **STR profiling** (gold standard); other cell lines (self-isolated human cells, all animal cells) may use STR, morphology, or surface-marker identification.
- **(c) Self-isolated cell ethics**: Animal-derived self-isolated cells require animal ethics approval + number; human-derived require Helsinki + human ethics approval + number (penalized under Checklist 2/3 if missing).
- **(d) Exemptions (do NOT flag missing mycoplasma/authentication)**: Peripheral blood mononuclear cells (PBMCs) or platelets isolated from peripheral blood; cell populations extracted from drainage/lavage/lymph fluid solely for direct molecular/content assay without directed cell culture/manipulation.
