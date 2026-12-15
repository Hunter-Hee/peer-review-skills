#!/usr/bin/env python3
"""Zero-dependency Word (.docx) editorial QA report exporter.

Renders a fixed, consistent, jargon-free Simplified Chinese Word report
(<manuscript_stem>_同行评审质检报告.docx) from structured report JSON +
score_summary.json produced by score_review.py.

Zero third-party dependencies (Python 3 standard library only).
"""

from __future__ import annotations

import argparse
import datetime
import json
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

AXIS_ORDER = ["methodology", "data-integrity", "results-claims", "references"]

AXIS_CN = {
    "methodology": "一、方法合理性与伦理合规",
    "data-integrity": "二、数据可靠性与图文一致性",
    "results-claims": "三、数据统计与结果解读合理性",
    "references": "四、参考文献规范与误引/漏引核查",
}

AXIS_SHORT_CN = {
    "methodology": "方法合理性与伦理合规",
    "data-integrity": "数据可靠性与图文一致性",
    "results-claims": "数据统计与结果解读合理性",
    "references": "参考文献核查",
}

SEVERITY_META = {
    "FATAL": ("致命缺陷", "B91C1C"),
    "MAJOR": ("重大问题", "C2410C"),
    "MINOR": ("常规问题", "1D4ED8"),
    "ADVISORY": ("编辑提示", "0F766E"),
    "VERIFY": ("待人工核实", "92400E"),
}

FONT_ZH = "Microsoft YaHei"
FONT_EN = "Calibri"


def _xml_text(s: str) -> str:
    # Remove control chars illegal in XML 1.0
    cleaned = "".join(ch for ch in str(s or "") if ch in ("\t", "\n", "\r") or ord(ch) >= 0x20)
    return escape(cleaned)


def _rpr(size_half_pt: int = 21, bold: bool = False, italic: bool = False, color: str = "1F2937") -> str:
    b_tag = "<w:b/>" if bold else ""
    i_tag = "<w:i/>" if italic else ""
    return (
        "<w:rPr>"
        f'<w:rFonts w:ascii="{FONT_EN}" w:hAnsi="{FONT_EN}" w:eastAsia="{FONT_ZH}" w:cs="{FONT_EN}"/>'
        f"{b_tag}{i_tag}"
        f'<w:color w:val="{color}"/>'
        f'<w:sz w:val="{size_half_pt}"/><w:szCs w:val="{size_half_pt}"/>'
        "</w:rPr>"
    )


def _run(text: str, size_half_pt: int = 21, bold: bool = False, italic: bool = False, color: str = "1F2937") -> str:
    lines = str(text or "").split("\n")
    out = []
    rpr = _rpr(size_half_pt, bold, italic, color)
    for idx, line in enumerate(lines):
        if idx > 0:
            out.append("<w:r><w:br/></w:r>")
        out.append(f'<w:r>{rpr}<w:t xml:space="preserve">{_xml_text(line)}</w:t></w:r>')
    return "".join(out)


def _para(
    runs_xml: str,
    space_before: int = 60,
    space_after: int = 100,
    line_spacing: int = 300,
    align: str | None = None,
    left_indent: int = 0,
    shading: str | None = None,
    left_border: str | None = None,
    bottom_border: str | None = None,
    keep_next: bool = False,
) -> str:
    ppr = [
        f'<w:spacing w:before="{space_before}" w:after="{space_after}" w:line="{line_spacing}" w:lineRule="auto"/>'
    ]
    if align:
        ppr.append(f'<w:jc w:val="{align}"/>')
    if left_indent:
        ppr.append(f'<w:ind w:left="{left_indent}"/>')
    if shading:
        ppr.append(f'<w:shd w:val="clear" w:color="auto" w:fill="{shading}"/>')
    borders = []
    if left_border:
        borders.append(f'<w:left w:val="single" w:sz="18" w:space="8" w:color="{left_border}"/>')
    if bottom_border:
        borders.append(f'<w:bottom w:val="single" w:sz="8" w:space="4" w:color="{bottom_border}"/>')
    if borders:
        ppr.append("<w:pBdr>" + "".join(borders) + "</w:pBdr>")
    if keep_next:
        ppr.append("<w:keepNext/>")
    return f"<w:p><w:pPr>{''.join(ppr)}</w:pPr>{runs_xml}</w:p>"


def _h1(text: str) -> str:
    return _para(
        _run(text, size_half_pt=30, bold=True, color="1E3A8A"),
        space_before=280,
        space_after=140,
        bottom_border="BFDBFE",
        keep_next=True,
    )


def _h2(text: str) -> str:
    return _para(
        _run(text, size_half_pt=25, bold=True, color="1E40AF"),
        space_before=220,
        space_after=100,
        keep_next=True,
    )


def _callout(title: str, body: str, fill: str, border_color: str, title_color: str) -> str:
    runs = _run(title + "：", size_half_pt=21, bold=True, color=title_color) + _run(body, size_half_pt=21, color="1F2937")
    return _para(
        runs,
        space_before=80,
        space_after=120,
        left_indent=180,
        shading=fill,
        left_border=border_color,
    )


def _table(headers: list[str], rows: list[list[str]], col_widths_dxa: list[int]) -> str:
    total_w = sum(col_widths_dxa)
    tbl_pr = (
        "<w:tblPr>"
        f'<w:tblW w:w="{total_w}" w:type="dxa"/>'
        '<w:tblBorders>'
        '<w:top w:val="single" w:sz="6" w:space="0" w:color="CBD5E1"/>'
        '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="CBD5E1"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="E2E8F0"/>'
        '<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        '</w:tblBorders>'
        '<w:tblCellMar>'
        '<w:top w:w="90" w:type="dxa"/><w:bottom w:w="90" w:type="dxa"/>'
        '<w:left w:w="130" w:type="dxa"/><w:right w:w="130" w:type="dxa"/>'
        '</w:tblCellMar>'
        "</w:tblPr>"
    )
    grid = "<w:tblGrid>" + "".join(f'<w:gridCol w:w="{w}"/>' for w in col_widths_dxa) + "</w:tblGrid>"

    def make_row(cells: list[str], is_header: bool = False, shade: str | None = None) -> str:
        tcs = []
        for idx, val in enumerate(cells):
            w = col_widths_dxa[idx] if idx < len(col_widths_dxa) else 2000
            shd = f'<w:shd w:val="clear" w:color="auto" w:fill="{shade}"/>' if shade else ""
            tc_pr = f'<w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>{shd}<w:vAlign w:val="center"/></w:tcPr>'
            p = _para(
                _run(val, size_half_pt=20, bold=is_header, color="1E3A8A" if is_header else "1F2937"),
                space_before=20,
                space_after=20,
                line_spacing=260,
            )
            tcs.append(f"<w:tc>{tc_pr}{p}</w:tc>")
        tr_pr = "<w:trPr><w:tblHeader/></w:trPr>" if is_header else ""
        return f"<w:tr>{tr_pr}{''.join(tcs)}</w:tr>"

    row_xmls = [make_row(headers, is_header=True, shade="EFF6FF")]
    for r_idx, r in enumerate(rows):
        shade = "F8FAFC" if r_idx % 2 == 1 else None
        row_xmls.append(make_row(r, is_header=False, shade=shade))
    return f"<w:tbl>{tbl_pr}{grid}{''.join(row_xmls)}</w:tbl>"


def _render_finding_block(num: int, item: dict, is_reference_axis: bool) -> list[str]:
    sev = (item.get("severity") or "ADVISORY").upper()
    sev_cn, sev_color = SEVERITY_META.get(sev, ("编辑提示", "0F766E"))
    ded = int(item.get("deduction") or 0)
    title = (item.get("title") or item.get("rule_name") or "质检问题").strip()
    criterion = (item.get("criterion") or "").strip()
    location = (item.get("location") or item.get("anchor") or "").strip()
    quote = (item.get("quote") or "").strip()
    finding = (item.get("finding") or "").strip()

    if is_reference_axis:
        badge = f"【{sev_cn}｜仅记录不扣分】"
    elif ded > 0:
        badge = f"【{sev_cn}｜扣 {ded} 分】"
    else:
        badge = f"【{sev_cn}｜不扣分】"

    blocks: list[str] = []
    # Heading line
    head_runs = (
        _run(f"{num}. ", size_half_pt=22, bold=True, color="111827")
        + _run(badge + " ", size_half_pt=21, bold=True, color=sev_color)
        + _run(title, size_half_pt=22, bold=True, color="111827")
    )
    blocks.append(_para(head_runs, space_before=160, space_after=60, keep_next=True))

    # Criterion (human-readable 1-sentence standard)
    if criterion:
        blocks.append(
            _para(
                _run("判断依据：", size_half_pt=20, bold=True, color="374151")
                + _run(criterion, size_half_pt=20, color="374151"),
                space_before=20,
                space_after=50,
                left_indent=240,
            )
        )

    # Location
    if location:
        blocks.append(
            _para(
                _run("原文位置：", size_half_pt=20, bold=True, color="374151")
                + _run(location, size_half_pt=20, color="1F2937"),
                space_before=20,
                space_after=50,
                left_indent=240,
            )
        )

    # Verbatim quote block (1-3 complete sentences, light gray shading)
    if quote:
        blocks.append(
            _para(
                _run("原文摘录：", size_half_pt=19, bold=True, color="4B5563")
                + _run(quote, size_half_pt=19, italic=True, color="374151"),
                space_before=30,
                space_after=60,
                left_indent=360,
                shading="F3F4F6",
                left_border="94A3B8",
            )
        )

    # Problem description
    if finding:
        blocks.append(
            _para(
                _run("问题描述：", size_half_pt=20, bold=True, color="111827")
                + _run(finding, size_half_pt=20, color="1F2937"),
                space_before=20,
                space_after=100,
                left_indent=240,
            )
        )

    return blocks


def build_document_xml(payload: dict, score_summary: dict | None) -> str:
    meta = payload.get("metadata") or {}
    axis_notes = payload.get("axis_notes") or {}
    coverage = payload.get("coverage") or []

    # Prefer processed_findings from score_summary when available (authoritative deduplication & deductions)
    if score_summary and "processed_findings" in score_summary:
        findings = score_summary["processed_findings"]
        total_score = score_summary.get("total_score", 0)
        risk_tier = score_summary.get("risk_tier", "中风险")
        axis_scores = score_summary.get("axis_scores", {})
        sev_counts = score_summary.get("severity_counts", {})
        fatal_findings = score_summary.get("fatal_findings", [])
        retracted_alerts = score_summary.get("retracted_ref_alerts", [])
    else:
        findings = payload.get("findings") or []
        total_score = payload.get("total_score", 0)
        risk_tier = payload.get("risk_tier", "中风险")
        axis_scores = payload.get("axis_scores", {})
        sev_counts = payload.get("severity_counts", {})
        fatal_findings = [f for f in findings if (f.get("severity") or "").upper() == "FATAL" and not f.get("deduplicated")]
        retracted_alerts = [f for f in findings if f.get("is_retracted_ref")]

    body_parts: list[str] = []

    # Title banner
    body_parts.append(
        _para(
            _run("学术稿件同行评审质检报告", size_half_pt=40, bold=True, color="1E3A8A"),
            space_before=60,
            space_after=60,
            align="center",
        )
    )
    subtitle_bits = []
    if meta.get("manuscript_name"):
        subtitle_bits.append(f"原稿文件：{meta['manuscript_name']}")
    subtitle_bits.append(f"报告日期：{meta.get('report_date') or datetime.date.today().isoformat()}")
    body_parts.append(
        _para(
            _run("    |    ".join(subtitle_bits), size_half_pt=19, color="6B7280"),
            space_before=0,
            space_after=200,
            align="center",
            bottom_border="CBD5E1",
        )
    )

    # Section 1: Manuscript profile
    body_parts.append(_h1("一、稿件档案与清点清单"))
    profile_rows = [
        ["稿件文件名", meta.get("manuscript_name", "未提供")],
        ["稿件标题", meta.get("title", "未提供")],
        ["稿件类型", meta.get("article_type_cn", "生物医学研究")],
        ["适用评审标准", meta.get("applied_standards_cn", "生物医学同行评审标准")],
        ["内容清点", meta.get("inventory_summary", "已完成全文及图表清点")],
        ["补充材料情况", meta.get("supplementary_status", "正文未提及补充材料")],
    ]
    if meta.get("input_mode_note"):
        profile_rows.append(["输入方式说明", meta["input_mode_note"]])
    body_parts.append(_table(["项目", "内容"], profile_rows, [2300, 7000]))

    # Section 2: Executive evaluation
    body_parts.append(_h1("二、综合评估"))
    risk_color = "B91C1C" if "高风险" in risk_tier else ("C2410C" if "中风险" in risk_tier else "15803D")
    risk_fill = "FEF2F2" if "高风险" in risk_tier else ("FFF7ED" if "中风险" in risk_tier else "F0FDF4")
    summary_line = (
        f"总分 {total_score} / 100 分    ｜    综合风险评级：{risk_tier}\n"
        f"唯一问题统计：致命缺陷 {sev_counts.get('FATAL', 0)} 项 ｜ "
        f"重大问题 {sev_counts.get('MAJOR', 0)} 项 ｜ "
        f"常规问题 {sev_counts.get('MINOR', 0)} 项 ｜ "
        f"编辑提示 {sev_counts.get('ADVISORY', 0)} 项 ｜ "
        f"待人工核实 {sev_counts.get('VERIFY', 0)} 项"
    )
    body_parts.append(_callout("综合结论", summary_line, risk_fill, risk_color, risk_color))

    # Score table
    score_rows: list[list[str]] = []
    for axis in AXIS_ORDER:
        info = axis_scores.get(axis, {})
        axis_items = [f for f in findings if f.get("axis") == axis and not f.get("deduplicated")]
        if axis == "references":
            score_str = "仅记录不扣分"
            ded_str = "0"
        else:
            sc = info.get("score", 0)
            mx = info.get("max_score", 0)
            dd = info.get("deducted", 0)
            score_str = f"{sc} / {mx}"
            ded_str = f"-{dd}" if dd else "0"
        cnt_bits = []
        for sev_key in ["FATAL", "MAJOR", "MINOR", "ADVISORY", "VERIFY"]:
            c = sum(1 for x in axis_items if (x.get("severity") or "").upper() == sev_key)
            if c:
                cnt_bits.append(f"{SEVERITY_META[sev_key][0]} {c} 项")
        overview = "、".join(cnt_bits) if cnt_bits else "未发现明显问题"
        score_rows.append([AXIS_CN[axis], score_str, ded_str, overview])

    total_ded = 100 - int(total_score)
    score_rows.append(["合计", f"{total_score} / 100", f"-{total_ded}" if total_ded else "0", risk_tier])
    body_parts.append(_table(["质检维度", "得分 / 满分", "扣分", "问题概况"], score_rows, [2900, 1500, 900, 4000]))

    # Fatal & Retracted alerts
    if fatal_findings:
        fatal_text = "\n".join(
            f"• {x.get('location') or x.get('anchor') or '见正文'}：{x.get('finding', '')}" for x in fatal_findings
        )
        body_parts.append(_callout("致命缺陷红牌告警", fatal_text, "FEF2F2", "B91C1C", "B91C1C"))
    else:
        body_parts.append(
            _callout(
                "致命缺陷红牌区",
                meta.get("fatal_clear_note") or "未检出致命缺陷。",
                "F0FDF4",
                "16A34A",
                "15803D",
            )
        )

    if retracted_alerts:
        ret_text = "\n".join(
            f"• {x.get('location') or x.get('anchor') or '参考文献'}：{x.get('finding', '')}" for x in retracted_alerts
        )
        body_parts.append(_callout("撤稿引文告警", ret_text, "FEF2F2", "B91C1C", "B91C1C"))
    else:
        body_parts.append(
            _callout(
                "撤稿引文告警区",
                meta.get("retraction_clear_note") or "未检出已撤稿或存在关注声明的参考文献。",
                "F0FDF4",
                "16A34A",
                "15803D",
            )
        )

    # Section 3: Four axes details (unique findings only; duplicates collapsed into 1-line note)
    body_parts.append(_h1("三、分维度质检明细"))

    for axis in AXIS_ORDER:
        info = axis_scores.get(axis, {})
        if axis == "references":
            sec_title = f"{AXIS_CN[axis]}（仅记录不扣分）"
        else:
            sec_title = f"{AXIS_CN[axis]}（{info.get('score', 0)} / {info.get('max_score', 0)} 分）"
        body_parts.append(_h2(sec_title))

        note = (axis_notes.get(axis) or "").strip()
        if note:
            body_parts.append(_para(_run(note, size_half_pt=20, color="374151"), space_before=40, space_after=80))

        unique_items = [f for f in findings if f.get("axis") == axis and not f.get("deduplicated")]
        dup_count = sum(1 for f in findings if f.get("axis") == axis and f.get("deduplicated"))

        if not unique_items:
            body_parts.append(
                _para(_run("本维度未发现新增独立问题。", size_half_pt=20, color="6B7280"), space_before=40, space_after=80)
            )
        else:
            for idx, item in enumerate(unique_items, start=1):
                body_parts.extend(_render_finding_block(idx, item, is_reference_axis=(axis == "references")))

        if dup_count > 0:
            body_parts.append(
                _para(
                    _run(
                        f"注：本维度另有 {dup_count} 项跨维度重复问题已在前序维度中计扣并详述，此处不重复列出。",
                        size_half_pt=19,
                        italic=True,
                        color="6B7280",
                    ),
                    space_before=40,
                    space_after=100,
                )
            )

    # Section 4: Coverage & Human Verification summary
    body_parts.append(_h1("四、核查覆盖范围与待人工核实汇总"))

    if coverage:
        body_parts.append(_h2("（一）实际核查覆盖范围"))
        for line in coverage:
            body_parts.append(
                _para(_run(f"• {line}", size_half_pt=20, color="1F2937"), space_before=20, space_after=50, left_indent=180)
            )

    review_items = [
        f
        for f in findings
        if not f.get("deduplicated") and (f.get("severity") or "").upper() in ("VERIFY", "ADVISORY")
    ]
    body_parts.append(_h2("（二）待编辑复核与人工核实清单"))
    if review_items:
        rv_rows = []
        for f in review_items:
            sev_cn = SEVERITY_META.get((f.get("severity") or "VERIFY").upper(), ("待人工核实", "92400E"))[0]
            rv_rows.append([
                sev_cn,
                AXIS_SHORT_CN.get(f.get("axis", ""), ""),
                f.get("location") or f.get("anchor") or "见正文",
                f.get("finding", ""),
            ])
        body_parts.append(_table(["类型", "所属维度", "原文位置", "复核要点"], rv_rows, [1300, 1800, 2000, 4200]))
    else:
        body_parts.append(_para(_run("本次质检无待人工核实项。", size_half_pt=20, color="6B7280")))

    sect_pr = (
        "<w:sectPr>"
        '<w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="708" w:footer="708" w:gutter="0"/>'
        "</w:sectPr>"
    )

    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{''.join(body_parts)}{sect_pr}</w:body>"
        "</w:document>"
    )


CONTENT_TYPES_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
</Types>"""

ROOT_RELS_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""

DOC_RELS_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>"""

STYLES_XML = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:docDefaults>
    <w:rPrDefault>
      <w:rPr>
        <w:rFonts w:ascii="{FONT_EN}" w:hAnsi="{FONT_EN}" w:eastAsia="{FONT_ZH}" w:cs="{FONT_EN}"/>
        <w:sz w:val="21"/><w:szCs w:val="21"/>
        <w:color w:val="1F2937"/>
      </w:rPr>
    </w:rPrDefault>
  </w:docDefaults>
</w:styles>"""


def write_docx(out_path: Path, document_xml: str) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", CONTENT_TYPES_XML)
        zf.writestr("_rels/.rels", ROOT_RELS_XML)
        zf.writestr("word/_rels/document.xml.rels", DOC_RELS_XML)
        zf.writestr("word/styles.xml", STYLES_XML)
        zf.writestr("word/document.xml", document_xml)


def main() -> int:
    parser = argparse.ArgumentParser(description="Export a clean Chinese editorial QA report as .docx.")
    parser.add_argument("report_json", help="Path to structured report payload JSON.")
    parser.add_argument("--score-summary", help="Optional path to score_summary.json from score_review.py.")
    parser.add_argument("--out", required=True, help="Output .docx file path (e.g. <stem>_同行评审质检报告.docx).")
    args = parser.parse_args()

    payload = json.loads(Path(args.report_json).resolve().read_text(encoding="utf-8"))
    score_summary = None
    if args.score_summary:
        score_summary = json.loads(Path(args.score_summary).resolve().read_text(encoding="utf-8"))

    doc_xml = build_document_xml(payload, score_summary)
    out_path = Path(args.out).resolve()
    write_docx(out_path, doc_xml)

    print(json.dumps({"status": "ok", "docx_path": str(out_path), "size_bytes": out_path.stat().st_size}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
