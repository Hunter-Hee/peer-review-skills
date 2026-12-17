---
name: peer-review
description: Run a four-axis biomedical manuscript peer-review QA on a Word (.docx) file and produce a formatted Chinese Word (.docx) QA report with 100-point scoring.
disable-model-invocation: true
---

# Peer-Review QA Orchestrator

Four-axis quality assurance for English biomedical `.docx` manuscripts. Deterministic work runs in zero-dependency Python scripts; the four **Axes** run in **parallel isolated subagents** so strengths on one Axis never mask defects on another.

All internal reasoning uses the English standards; **the final Word QA Report and chat summary are written exclusively for academic editors in clean Simplified Chinese** — zero programmatic jargon, zero internal codes, and zero unnecessary bilingual parenthetical translations.

## Process

### 1. Pin input and prepare workspace

Two input modes are supported:

- **Mode A — Local `.docx` path (or folder with main `.docx` + Supplementary Materials) [Preferred]**:
  Run the unpack script located at `scripts/unpack_docx.py` inside this `peer-review` skill directory (outputs to an OS temp directory so the user's folder stays clean):
  ```bash
  python "<peer_review_skill_dir>/scripts/unpack_docx.py" "<input_path>"
  ```
  - If `<input_path>` is a folder with multiple files, the script returns `"status": "needs_confirmation"` with the file list (name, size, modified time, suggested role). **Pause the workflow immediately** — ask the user once to confirm which file is the current main manuscript, which are supplementary materials, and which (e.g. older drafts, response letters, previous QA reports) to skip. Then re-run with explicit confirmation:
    ```bash
    python "<peer_review_skill_dir>/scripts/unpack_docx.py" "<input_path>" --main "<main_filename>" --supp "<supp1>" "<supp2>"
    ```
  Read `<work_dir>/inventory.json`. Output `.docx` report path will be `<original_docx_dir>/<source_stem>_同行评审质检报告.docx`.
- **Mode B — Chat-attached manuscript pages (user dragged a `.docx` into chat and the UI rendered page images without exposing a local path)**:
  Do **not** block the user, and **never mislabel the upload as a "PDF"** (describe it neutrally as `"上传稿件（共 N 页）"`). Proceed with all four Axes using the uploaded pages, transcribe the reference list into a temp `manuscript.md` so `audit_references.py` still runs online CrossRef/PubMed verification, and set the output `.docx` path to `<current_workspace>/<concise_manuscript_stem>_同行评审质检报告.docx`. Include a gentle 1-line tip at the end of the chat summary noting that pasting the local `.docx` path next time enables lossless XML table/image parsing and co-located report output.

If neither a path nor an attached manuscript was provided, ask for one before continuing.

### 2. Triage Article Type and Disclosed Domains

Read `inventory.json` plus Title, Abstract, and Methods opening paragraphs (or the first pages in Mode B). Consult `review-standards` to assign:
- Exact **Article Type** (`A1 Clinical`, `A2 Basic`, `A3 Composite`, `B1 Systematic Review`, `B2 Meta-analysis`, or `C Review`).
- Exact list of **Disclosed Domain** files to load (skip `biomed-ethics.md` for pure public-database secondary studies).

### 3. Dispatch four parallel Axis subagents

Launch all four subagents **in parallel** so each runs in its own isolated context window:

1. **Methodology & Ethics subagent**: Invoke `check-methodology`. Pass `<work_dir>`, `Article Type`, and the exact Disclosed Domain file paths from step 2.
2. **Data Integrity subagent**: Invoke `check-data-integrity`. Pass `<work_dir>`, `Article Type`, and `<work_dir>/inventory.json`.
3. **Results & Claims subagent**: Invoke `check-results-claims`. Pass `<work_dir>`, `Article Type`, and the exact Disclosed Domain file paths from step 2.
4. **References subagent**: Invoke `check-references`. Pass `<work_dir>` and `<peer_review_skill_dir>/scripts/audit_references.py` (online CrossRef/PubMed verification enabled by default).

### 4. Compute deterministic 100-point score

Merge the four Axes' standardized Finding JSON arrays into `<work_dir>/findings.json` (wrapping as `{"findings": [...], "axis_coverage": {"methodology": "checked", "data-integrity": "checked", "results-claims": "checked", "references": "checked"}}`; mark any skipped Axis `"not_checked"` or `"partial"` if the user requested a scoped check) and run:

```bash
python "<peer_review_skill_dir>/scripts/score_review.py" "<work_dir>/findings.json"
```

Read `<work_dir>/score_summary.json`. Never calculate or alter scores by hand.

### 5. Export the fixed-template Chinese Word QA Report (`.docx`)

Assemble `<work_dir>/report_payload.json` with keys `metadata`, `axis_notes`, and `coverage` (all written in clean editorial Chinese — **never** include `dedup_key`, `fatal_override`, `online_status`, `.md` filenames, `A3.3`/`D5` rule codes, `[Pxxx]`/`[Lxxx]` tags, English severity enums, or unnecessary parenthetical English translations like `稿件类型（Article Type）`), then render the Word report:

```bash
python "<peer_review_skill_dir>/scripts/export_docx.py" "<work_dir>/report_payload.json" --score-summary "<work_dir>/score_summary.json" --out "<output_docx_path>"
```

Save **only** this `.docx` report (`<原稿文件名>_同行评审质检报告.docx`) in the target directory — do not leave a duplicate `.md` report beside it.

### 6. Output compact chat summary

Display a concise **10–15 line** jargon-free Chinese summary in the chat:
- 核心处理建议与综合风险评级（如有封顶线原因或局部核查限制，首行直接说明）
- 稿件类型、100 分制参考总分（附 3 个计分维度得分；局部核查不输出整稿总分）
- 唯一问题统计（致命缺陷 / 重大问题 / 常规问题 / 编辑提示 / 待人工核实）
- Top 3 最关键问题（优先列出致命缺陷与撤稿引文）
- Word 质检报告的本地文件路径链接（`<原稿文件名>_同行评审质检报告.docx`）
- *(仅在 Mode B 附件上传时)* 末尾附 1 句温和提示：下次直接粘贴 `.docx` 本地路径可启用原生表格/原图无损解析，并自动保存至原稿同级目录。
