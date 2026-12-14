---
name: peer-review
description: Run a four-axis biomedical manuscript peer-review QA on a Word (.docx) file and produce a Chinese structured QA report with 100-point scoring.
disable-model-invocation: true
---

# Peer-Review QA Orchestrator

Four-axis quality assurance for English biomedical `.docx` manuscripts. Deterministic work runs in Python scripts; the four **Axes** run in **parallel isolated subagents** so strengths on one Axis never mask defects on another.

All internal reasoning uses the English standards; **write the final QA Report and chat summary in Simplified Chinese** (retaining key English academic terms and verbatim Evidence Anchors).

## Process

### 1. Pin input and unpack `.docx`

Confirm the user supplied a `.docx` file path (or a folder containing the main `.docx` + Supplementary Materials). If missing, ask for it before doing anything else.

Run the unpack script located at `scripts/unpack_docx.py` inside this `peer-review` skill directory (resolve its absolute path from this `SKILL.md`'s folder; it outputs to an OS temp directory so the user's folder stays clean):

```bash
python "<peer_review_skill_dir>/scripts/unpack_docx.py" "<input_path>"
```

Read `<work_dir>/inventory.json`. If unpacking fails, report the error and stop.

### 2. Triage Article Type and Disclosed Domains

Read `inventory.json` plus Title, Abstract, and Methods opening paragraphs from `<work_dir>/manuscript.md`. Consult `review-standards` to assign:
- Exact **Article Type** (`A1 Clinical`, `A2 Basic`, `A3 Composite` with exact sub-combination, `B1 Systematic Review`, `B2 Meta-analysis`, or `C Review`).
- Exact list of **Disclosed Domain** files to load (including whether `biomed-ethics.md` applies; skip ethics for pure public-database secondary studies).

### 3. Dispatch four parallel Axis subagents

Launch all four subagents **in parallel** so each runs in its own clean context window:

1. **Methodology & Ethics subagent**: Invoke `check-methodology`. Pass `<work_dir>`, `Article Type`, and the exact Disclosed Domain file paths from step 2.
2. **Data Integrity subagent**: Invoke `check-data-integrity`. Pass `<work_dir>`, `Article Type`, and `<work_dir>/inventory.json`.
3. **Results & Claims subagent**: Invoke `check-results-claims`. Pass `<work_dir>`, `Article Type`, and the exact Disclosed Domain file paths from step 2.
4. **References subagent**: Invoke `check-references`. Pass `<work_dir>` and the absolute path `<peer_review_skill_dir>/scripts/audit_references.py` (online CrossRef/PubMed verification enabled by default).

### 4. Compute deterministic 100-point score

Collect the JSON Findings arrays returned by all four subagents, merge them into `<work_dir>/findings.json`, and run:

```bash
python "<peer_review_skill_dir>/scripts/score_review.py" "<work_dir>/findings.json"
```

Read `<work_dir>/score_summary.json`. Never calculate or override scores by hand.

### 5. Write the Chinese Structured QA Report

Save `<manuscript_stem>_质检报告.md` **in the same directory as the original `.docx`** with these sections (keep all four Axes separate — never merge or rerank across Axes):

1. **稿件档案与清点清单**：原稿文件名、稿件类型（Article Type）、挂载的领域规则、正文段落数 / Table 数 / Figure 数 / 补充材料提供情况。
2. **综合评估**：
   - 总分（`score / 100`）、分轴得分（方法与伦理 `x/35`、数据可靠性 `x/35`、统计与结果解读 `x/30`、参考文献 `仅记录不扣分`）、综合风险评级（`risk_tier`）。
   - **致命缺陷红牌区**（若 `fatal_override` 为真，置顶列出所有 `FATAL` 项）。
   - **撤稿引文告警区**（若 `retracted_ref_alerts` 非空，置顶高亮列出）。
3. **四大分轴质检明细**（依次分节：`一、方法合理性与伦理合规`、`二、数据可靠性与图文一致性`、`三、数据统计与结果解读合理性`、`四、参考文献规范与误引/漏引核查`）：
   - 每条列明：`严重度`、`规则编号`、`扣分/去重说明`、`原文锚点（[Pxxx] + 原文引述）`、`问题描述`。
4. **核查覆盖清单与待人工核实（VERIFY）汇总**：列出各轴实际核查过的 Table/Figure/补充材料清单，并集中汇总所有 `VERIFY` 与 `ADVISORY` 项供编辑快速复核。

### 6. Output compact chat summary

In the chat reply, display a concise **10–15 line** Chinese dashboard so the editor grasps the situation in 10 seconds:
- 稿件类型 & 综合风险评级 & 100 分制总分（附 3 个计分轴分项分）
- 严重度计数（`FATAL / MAJOR / MINOR / ADVISORY / VERIFY`）
- Top 3 最关键问题（优先列出致命缺陷与撤稿引文）
- 完整质检报告的本地文件路径链接（`<manuscript_stem>_质检报告.md`）
