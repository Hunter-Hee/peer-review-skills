#!/usr/bin/env python3
"""Unpack a manuscript .docx (or folder containing .docx + supplementary files)
into structured Markdown with [Pxxx] anchors + human-readable section-paragraph
labels (e.g., 方法部分第 3 段), Markdown tables, extracted images, and an Audit
Inventory JSON.

Handles Word <w:sdt> content controls (Mendeley / EndNote / Zotero bibliographies).
Zero third-party dependencies (Python 3 standard library only).
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"

NS = {"w": W_NS, "a": A_NS, "r": R_NS}


def _tag(ns: str, local: str) -> str:
    return f"{{{ns}}}{local}"


def _read_relationships(zf: zipfile.ZipFile) -> dict[str, str]:
    rels: dict[str, str] = {}
    rel_path = "word/_rels/document.xml.rels"
    if rel_path not in zf.namelist():
        return rels
    root = ET.fromstring(zf.read(rel_path))
    for rel in root.findall(f"{{{REL_NS}}}Relationship"):
        rid = rel.attrib.get("Id", "")
        target = rel.attrib.get("Target", "")
        if rid and target:
            rels[rid] = target
    return rels


def _read_comments(zf: zipfile.ZipFile) -> dict[str, str]:
    comments: dict[str, str] = {}
    if "word/comments.xml" not in zf.namelist():
        return comments
    root = ET.fromstring(zf.read("word/comments.xml"))
    for c in root.findall(".//w:comment", NS):
        cid = c.attrib.get(_tag(W_NS, "id"), "")
        author = c.attrib.get(_tag(W_NS, "author"), "")
        text = "".join(t.text or "" for t in c.findall(".//w:t", NS)).strip()
        if cid and text:
            comments[cid] = f"{author}: {text}" if author else text
    return comments


def _extract_paragraph_text(p_elem: ET.Element, rels: dict[str, str], comments: dict[str, str]) -> tuple[str, list[str]]:
    """Extract paragraph text ignoring tracked deletions (w:del), keeping insertions (w:ins),
    and collecting embedded image targets."""
    parts: list[str] = []
    images: list[str] = []

    def walk(node: ET.Element) -> None:
        tag = node.tag
        if tag == _tag(W_NS, "del"):
            return
        if tag == _tag(W_NS, "t"):
            if node.text:
                parts.append(node.text)
            return
        if tag == _tag(W_NS, "tab"):
            parts.append("\t")
            return
        if tag in (_tag(W_NS, "br"), _tag(W_NS, "cr")):
            parts.append("\n")
            return
        if tag == _tag(W_NS, "commentReference"):
            cid = node.attrib.get(_tag(W_NS, "id"), "")
            if cid in comments:
                parts.append(f" [WORD_COMMENT: {comments[cid]}]")
            return
        if tag == _tag(A_NS, "blip"):
            rid = node.attrib.get(_tag(R_NS, "embed"), "")
            if rid in rels:
                target = rels[rid]
                images.append(target)
                parts.append(f" [IMAGE: {Path(target).name}]")
            return
        for child in node:
            walk(child)

    walk(p_elem)
    text = "".join(parts)
    text = re.sub(r"[ \t]+", " ", text).strip()
    return text, images


def _detect_heading_level(p_elem: ET.Element) -> int:
    ppr = p_elem.find("w:pPr", NS)
    if ppr is None:
        return 0
    pstyle = ppr.find("w:pStyle", NS)
    if pstyle is None:
        return 0
    val = pstyle.attrib.get(_tag(W_NS, "val"), "")
    m = re.match(r"(?:Heading|标题)\s*(\d)", val, re.IGNORECASE)
    if m:
        return min(int(m.group(1)), 4)
    if val.lower() == "title":
        return 1
    return 0


def _extract_table_md(tbl_elem: ET.Element, rels: dict[str, str], comments: dict[str, str]) -> str:
    rows: list[list[str]] = []
    for tr in tbl_elem.findall("w:tr", NS):
        row_cells: list[str] = []
        for tc in tr.findall("w:tc", NS):
            cell_paras = []
            for p in tc.findall("w:p", NS):
                txt, _ = _extract_paragraph_text(p, rels, comments)
                if txt:
                    cell_paras.append(txt)
            cell_text = " / ".join(cell_paras).replace("|", "\\|").replace("\n", " ")
            row_cells.append(cell_text)
        if row_cells:
            rows.append(row_cells)
    if not rows:
        return ""
    col_count = max(len(r) for r in rows)
    normalized = [r + [""] * (col_count - len(r)) for r in rows]
    lines = [
        "| " + " | ".join(normalized[0]) + " |",
        "| " + " | ".join(["---"] * col_count) + " |",
    ]
    for r in normalized[1:]:
        lines.append("| " + " | ".join(r) + " |")
    return "\n".join(lines)


def _iter_block_elements(container: ET.Element):
    """Yield <w:p> and <w:tbl> in document order, unwrapping <w:sdt>/<w:sdtContent>
    so Mendeley / Zotero / EndNote bibliographies and tables are never missed."""
    for child in container:
        if child.tag in (_tag(W_NS, "p"), _tag(W_NS, "tbl")):
            yield child
        elif child.tag == _tag(W_NS, "sdt"):
            sdt_content = child.find("w:sdtContent", NS)
            if sdt_content is not None:
                yield from _iter_block_elements(sdt_content)


def _friendly_section_name(raw_heading: str) -> str:
    """Map common English manuscript section headers to concise Chinese editorial names."""
    h = raw_heading.strip().lower()
    h = re.sub(r"^\d+[\.\)]\s*", "", h)
    mapping = [
        (r"^abstract\b", "摘要部分"),
        (r"^(introduction|background)\b", "引言部分"),
        (r"^(materials?\s+and\s+methods?|methods?|patients?\s+and\s+methods?|study\s+design)\b", "方法部分"),
        (r"^statistical\s+analysis\b", "统计分析部分"),
        (r"^results?\b", "结果部分"),
        (r"^discussion\b", "讨论部分"),
        (r"^conclusions?\b", "结论部分"),
        (r"^(ethics|ethical|declarations?|acknowledg(?:e)?ments?|funding|conflict)\b", "伦理与声明部分"),
        (r"^(references?|bibliography)\b", "参考文献"),
        (r"^(figure\s+legends?|legends?)\b", "图注部分"),
        (r"^supplementary\b", "补充材料"),
    ]
    for pat, label in mapping:
        if re.match(pat, h):
            return label
    short = raw_heading.strip()[:30]
    return f"「{short}」部分"


def _unpack_single_docx(docx_path: Path, out_dir: Path, md_filename: str = "manuscript.md") -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    tables_dir = out_dir / "tables"
    images_dir = out_dir / "images"
    tables_dir.mkdir(exist_ok=True)
    images_dir.mkdir(exist_ok=True)

    with zipfile.ZipFile(docx_path, "r") as zf:
        rels = _read_relationships(zf)
        comments = _read_comments(zf)

        extracted_images: list[str] = []
        for member in zf.namelist():
            if member.startswith("word/media/") and not member.endswith("/"):
                img_name = Path(member).name
                target_file = images_dir / img_name
                with zf.open(member) as src, open(target_file, "wb") as dst:
                    shutil.copyfileobj(src, dst)
                extracted_images.append(img_name)

        if "word/document.xml" not in zf.namelist():
            raise ValueError(f"Invalid .docx (missing word/document.xml): {docx_path}")
        doc_root = ET.fromstring(zf.read("word/document.xml"))

    body = doc_root.find("w:body", NS)
    if body is None:
        raise ValueError(f"Invalid .docx (missing w:body): {docx_path}")

    md_lines: list[str] = [f"# Unpacked Manuscript: {docx_path.name}", ""]
    pid = 0
    table_idx = 0
    detected_sections: list[dict] = []
    paragraph_locations: dict[str, str] = {}
    ref_section_pid: str | None = None
    all_text_for_mentions: list[str] = []

    current_section = "文首信息"
    sec_para_idx = 0

    section_pattern = re.compile(
        r"^(?:\d+[\.\)]\s*)?(abstract|introduction|background|methods?|materials?\s+and\s+methods?|"
        r"patients?\s+and\s+methods?|statistical\s+analysis|results?|discussion|conclusions?|"
        r"acknowledg(?:e)?ments?|declarations?|ethics|ethical\s+disclosure|funding|references?|"
        r"bibliography|figure\s+legends?|supplementary)\b",
        re.IGNORECASE,
    )

    for child in _iter_block_elements(body):
        if child.tag == _tag(W_NS, "p"):
            text, _ = _extract_paragraph_text(child, rels, comments)
            if not text:
                continue
            pid += 1
            pid_str = f"P{pid:03d}"
            all_text_for_mentions.append(text)
            heading_level = _detect_heading_level(child)
            is_short_header = len(text) < 80 and bool(section_pattern.match(text))

            if heading_level > 0 or is_short_header:
                hashes = "#" * (heading_level if heading_level > 0 else 2)
                current_section = _friendly_section_name(text)
                sec_para_idx = 0
                loc_label = f"{current_section}标题"
                paragraph_locations[pid_str] = loc_label
                md_lines.append(f"{hashes} [{pid_str}] {text}")
                md_lines.append("")
                detected_sections.append({"pid": pid_str, "title": text, "friendly_name": current_section})
                if re.match(r"^(?:\d+[\.\)]\s*)?(references?|bibliography)\b", text, re.IGNORECASE) and ref_section_pid is None:
                    ref_section_pid = pid_str
            else:
                sec_para_idx += 1
                loc_label = (
                    f"参考文献第 {sec_para_idx} 条"
                    if current_section == "参考文献"
                    else f"{current_section}第 {sec_para_idx} 段"
                )
                paragraph_locations[pid_str] = loc_label
                md_lines.append(f"[{pid_str}] ({loc_label}) {text}")
                md_lines.append("")

        elif child.tag == _tag(W_NS, "tbl"):
            table_md = _extract_table_md(child, rels, comments)
            if not table_md:
                continue
            table_idx += 1
            table_name = f"table_{table_idx:02d}.md"
            (tables_dir / table_name).write_text(table_md + "\n", encoding="utf-8")
            md_lines.append(f"<!-- TABLE {table_idx}: tables/{table_name} -->")
            md_lines.append(table_md)
            md_lines.append("")
            all_text_for_mentions.append(table_md)

    manuscript_md = "\n".join(md_lines)
    (out_dir / md_filename).write_text(manuscript_md, encoding="utf-8")
    (out_dir / "paragraph_locations.json").write_text(
        json.dumps(paragraph_locations, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    joined = "\n".join(all_text_for_mentions)
    table_mentions = sorted(set(re.findall(r"\bTable\s+S?\d+[A-Za-z]?\b", joined, re.IGNORECASE)))
    figure_mentions = sorted(set(re.findall(r"\b(?:Figure|Fig\.?)\s+S?\d+[A-Za-z]?\b", joined, re.IGNORECASE)))
    supp_mentions = sorted(
        set(
            re.findall(
                r"\bSupplementary\s+(?:Table|Figure|Fig\.?|Material|Materials|Data|File|Appendix)\s*[S\dA-Za-z]*\b",
                joined,
                re.IGNORECASE,
            )
        )
    )

    ref_estimate = 0
    if ref_section_pid:
        ref_num = int(ref_section_pid[1:])
        ref_estimate = max(0, pid - ref_num)

    return {
        "source_file": str(docx_path.resolve()),
        "source_stem": docx_path.stem,
        "work_dir": str(out_dir.resolve()),
        "manuscript_md": str((out_dir / md_filename).resolve()),
        "paragraph_locations_json": str((out_dir / "paragraph_locations.json").resolve()),
        "paragraph_count": pid,
        "table_count": table_idx,
        "table_files": [f"tables/table_{i:02d}.md" for i in range(1, table_idx + 1)],
        "image_count": len(extracted_images),
        "image_files": [f"images/{name}" for name in sorted(extracted_images)],
        "detected_sections": detected_sections,
        "table_mentions_in_text": table_mentions,
        "figure_mentions_in_text": figure_mentions,
        "supplementary_mentions_in_text": supp_mentions,
        "reference_section_start_pid": ref_section_pid,
        "reference_paragraph_count_estimate": ref_estimate,
        "word_comments_count": len(comments),
    }


def _pick_main_and_supp(input_path: Path) -> tuple[Path, list[Path]]:
    if input_path.is_file():
        if input_path.suffix.lower() != ".docx":
            raise ValueError(f"Expected a .docx file, got: {input_path}")
        return input_path, []

    if not input_path.is_dir():
        raise FileNotFoundError(f"Input path not found: {input_path}")

    docx_files = sorted(
        [p for p in input_path.iterdir() if p.is_file() and p.suffix.lower() == ".docx" and not p.name.startswith("~$")]
    )
    if not docx_files:
        raise FileNotFoundError(f"No .docx files found in directory: {input_path}")

    supp_kw = re.compile(r"(supp|appendix|table\s*s|fig\s*s|additional)", re.IGNORECASE)
    non_supp = [p for p in docx_files if not supp_kw.search(p.stem)]
    candidates = non_supp if non_supp else docx_files
    main_docx = max(candidates, key=lambda p: p.stat().st_size)
    other_files = sorted(
        [p for p in input_path.iterdir() if p.is_file() and p != main_docx and not p.name.startswith("~$")]
    )
    return main_docx, other_files


def main() -> int:
    parser = argparse.ArgumentParser(description="Unpack a manuscript .docx (or folder) for peer-review QA.")
    parser.add_argument("input_path", help="Path to a .docx file or a folder containing the main .docx + supplementary files.")
    parser.add_argument("--out-dir", help="Optional output working directory (defaults to OS temp directory).")
    args = parser.parse_args()

    input_path = Path(args.input_path).resolve()
    main_docx, supp_files = _pick_main_and_supp(input_path)

    if args.out_dir:
        work_dir = Path(args.out_dir).resolve()
        work_dir.mkdir(parents=True, exist_ok=True)
    else:
        slug = re.sub(r"[^A-Za-z0-9_-]+", "_", main_docx.stem)[:40] or "manuscript"
        work_dir = Path(tempfile.mkdtemp(prefix=f"peer_review_{slug}_"))

    inventory = _unpack_single_docx(main_docx, work_dir)
    inventory["supplementary_files_provided"] = []

    if supp_files:
        supp_root = work_dir / "supplementary"
        supp_root.mkdir(exist_ok=True)
        for idx, sf in enumerate(supp_files, start=1):
            entry = {"name": sf.name, "source_path": str(sf.resolve()), "unpacked_dir": None}
            if sf.suffix.lower() == ".docx":
                sub_dir = supp_root / f"supp_{idx:02d}_{re.sub(r'[^A-Za-z0-9_-]+', '_', sf.stem)[:30]}"
                sub_inv = _unpack_single_docx(sf, sub_dir, md_filename="supplementary.md")
                entry["unpacked_dir"] = str(sub_dir.resolve())
                entry["table_count"] = sub_inv["table_count"]
                entry["image_count"] = sub_inv["image_count"]
            inventory["supplementary_files_provided"].append(entry)

    inv_path = work_dir / "inventory.json"
    inv_path.write_text(json.dumps(inventory, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps({
        "status": "ok",
        "work_dir": str(work_dir),
        "inventory_json": str(inv_path),
        "manuscript_md": inventory["manuscript_md"],
        "source_stem": inventory["source_stem"],
        "paragraphs": inventory["paragraph_count"],
        "tables": inventory["table_count"],
        "images": inventory["image_count"],
        "supplementary_provided": len(inventory["supplementary_files_provided"]),
        "supplementary_mentioned": len(inventory["supplementary_mentions_in_text"]),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
