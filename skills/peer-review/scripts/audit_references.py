#!/usr/bin/env python3
"""Deterministic reference structural auditor + online CrossRef & PubMed verifier.

Reads an unpacked manuscript.md (and inventory.json), checks:
1. Local structural integrity: missing refs, uncited refs, out-of-order first appearance,
   and near-duplicate entries.
2. Online verification (default ON, disable with --offline): queries CrossRef API and
   PubMed E-utilities to verify DOI/PMID, detect Retracted / Expression of Concern status,
   and fetch real PubMed abstracts for claim-to-citation alignment.

Zero third-party dependencies (Python 3 standard library only).
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

USER_AGENT = "PeerReviewQA/1.0 (mailto:editorial-qa@example.org)"


def _http_get_json(url: str, timeout: int = 12) -> dict | None:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8", errors="replace"))
    except Exception:
        return None


def _http_get_text(url: str, timeout: int = 12) -> str | None:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except Exception:
        return None


def _expand_citation_group(group: str) -> list[int]:
    nums: list[int] = []
    for part in re.split(r"[,;]", group):
        part = part.strip()
        if not part:
            continue
        m_range = re.match(r"^(\d+)\s*[-–—]\s*(\d+)$", part)
        if m_range:
            start, end = int(m_range.group(1)), int(m_range.group(2))
            if 1 <= start <= end <= start + 50:
                nums.extend(range(start, end + 1))
        elif part.isdigit():
            val = int(part)
            if 1 <= val <= 999:
                nums.append(val)
    return nums


def _split_body_and_references(md_text: str) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    """Return (body_paragraphs, ref_paragraphs) as lists of (pid, text).
    Includes Markdown table rows and continuation lines in body_paragraphs, and
    recognizes numbered reference headings such as '6. References' or 'V. Bibliography'."""
    lines = md_text.splitlines()
    body_paras: list[tuple[str, str]] = []
    ref_paras: list[tuple[str, str]] = []
    in_refs = False
    table_idx = 0
    last_pid = "P000"

    ref_head_re = re.compile(r"^(?:(?:\d+|[IVXLCM]+)[\.\)\s]+)?(references?|bibliography)\b", re.IGNORECASE)
    post_ref_head_re = re.compile(
        r"^(?:(?:\d+|[IVXLCM]+)[\.\)\s]+)?(figure\s+legends?|tables?|supplementary|appendix)\b",
        re.IGNORECASE,
    )

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue

        m_tbl = re.match(r"^<!--\s*TABLE\s+(\d+):", stripped)
        if m_tbl:
            table_idx = int(m_tbl.group(1))
            continue

        m_head = re.match(r"^#+\s+\[(P\d+)\]\s+(.*)$", line)
        if m_head:
            pid, title = m_head.group(1), m_head.group(2).strip()
            last_pid = pid
            if ref_head_re.match(title):
                in_refs = True
                continue
            elif in_refs and post_ref_head_re.match(title):
                in_refs = False
                body_paras.append((pid, title))
                continue
            else:
                if not in_refs:
                    body_paras.append((pid, title))
                continue

        m_para = re.match(r"^\[(P\d+)\]\s+(?:\([^)]+\)\s+)?(.*)$", line)
        if m_para:
            pid, text = m_para.group(1), m_para.group(2).strip()
            last_pid = pid
            if in_refs:
                ref_paras.append((pid, text))
            else:
                body_paras.append((pid, text))
            continue

        # Capture Markdown table cells in body so table-only citations are never missed
        if not in_refs and stripped.startswith("|") and not re.match(r"^\|\s*---", stripped):
            t_pid = f"TABLE_{table_idx:02d}" if table_idx > 0 else "TABLE"
            body_paras.append((t_pid, stripped))
            continue

        # Capture soft-wrapped continuation lines inside paragraphs
        if not stripped.startswith("#") and not stripped.startswith("<!--"):
            if in_refs and ref_paras:
                prev_pid, prev_txt = ref_paras[-1]
                ref_paras[-1] = (prev_pid, f"{prev_txt} {stripped}")
            elif not in_refs and body_paras:
                body_paras.append((last_pid, stripped))

    return body_paras, ref_paras


def _parse_reference_entries(ref_paras: list[tuple[str, str]]) -> list[dict]:
    entries: list[dict] = []
    auto_idx = 0
    for pid, text in ref_paras:
        if not text:
            continue
        m = re.match(r"^(?:\[(\d+)\]|(\d+)[\.\)])\s+(.*)$", text)
        if m:
            num = int(m.group(1) or m.group(2))
            raw = m.group(3).strip()
        else:
            auto_idx += 1
            num = auto_idx
            raw = text
        doi_m = re.search(r"\b(10\.\d{4,9}/[-._;()/:A-Za-z0-9]+)", raw)
        doi = doi_m.group(1).rstrip(".,;)") if doi_m else None
        pmid_m = re.search(r"\bPMID:\s*(\d+)\b", raw, re.IGNORECASE)
        pmid = pmid_m.group(1) if pmid_m else None
        year_m = re.search(r"\b(19\d{2}|20\d{2})\b", raw)
        year = int(year_m.group(1)) if year_m else None
        entries.append({
            "num": num,
            "pid": pid,
            "raw": raw,
            "doi": doi,
            "pmid": pmid,
            "year": year,
        })
    return entries


_UNIT_EXPONENT_PREFIX_RE = re.compile(
    r"(?:/|\b(?:m|cm|mm|um|μm|nm|km|kg|g|mg|l|ml|s|ms|min|h|d|mol|mmol|hz|khz|mhz|10|e|x|×))$",
    re.IGNORECASE,
)


def _extract_in_text_citations(
    body_paras: list[tuple[str, str]],
) -> tuple[list[int], dict[int, list[str]], dict]:
    appearance_order: list[int] = []
    seen: set[int] = set()
    contexts: dict[int, list[str]] = {}

    # 1. Bracketed numeric: [1], [1, 2], [1-4], [2,5-7]
    bracket_re = re.compile(r"\[(\d+(?:\s*[-–—,;\s]\s*\d+)*)\]")
    # 2. Parenthetical numeric: (1), (1, 2), (1-4) — exclude math/stat assignments like = (1)
    paren_re = re.compile(r"(?<![=<>±%\w])\((\d+(?:\s*[-–—,;\s]\s*\d+)*)\)")
    # 3. Word superscript numeric preserved by unpack_docx.py: ^{1}, ^{1,3-4}
    sup_re = re.compile(r"\^\{(\d+(?:\s*[-–—,;\s]\s*\d+)*)\}")
    # Author-year detector (e.g., (Smith et al., 2020; Jones & Lee, 2021))
    author_year_re = re.compile(
        r"\([A-Z][A-Za-z\-]+(?:\s+(?:et\s+al\.|&\s+[A-Z][A-Za-z\-]+))?,?\s*(?:19|20)\d{2}[a-z]?"
        r"(?:;\s*[A-Z][^)]*(?:19|20)\d{2}[a-z]?)*\)"
    )

    author_year_hits = 0

    def record_nums(nums: list[int], pid: str) -> None:
        for n in nums:
            if n not in seen:
                seen.add(n)
                appearance_order.append(n)
            contexts.setdefault(n, [])
            if pid not in contexts[n]:
                contexts[n].append(pid)

    for pid, text in body_paras:
        author_year_hits += len(author_year_re.findall(text))
        matches: list[tuple[int, list[int]]] = []

        for m in bracket_re.finditer(text):
            matches.append((m.start(), _expand_citation_group(m.group(1))))

        for m in paren_re.finditer(text):
            raw_grp = m.group(1).strip()
            # Skip obvious single-year or zero expressions
            if raw_grp == "0":
                continue
            matches.append((m.start(), _expand_citation_group(raw_grp)))

        for m in sup_re.finditer(text):
            prefix = text[: m.start()]
            # Skip scientific/unit exponents like m^{2}, cm^{3}, kg/m^{2}, 10^{3}
            if _UNIT_EXPONENT_PREFIX_RE.search(prefix):
                continue
            matches.append((m.start(), _expand_citation_group(m.group(1))))

        matches.sort(key=lambda x: x[0])
        for _, nums in matches:
            record_nums(nums, pid)

    if not appearance_order and author_year_hits > 0:
        style_info = {
            "mode": "author_year_or_unsupported",
            "author_year_hits": author_year_hits,
            "note": "Detected author-year citation style; automated numeric uncited/order check skipped to avoid false positives.",
        }
        return [], {}, style_info

    style_info = {
        "mode": "numeric",
        "author_year_hits": author_year_hits,
        "note": "Numeric citation extraction completed across paragraphs and tables.",
    }
    return appearance_order, contexts, style_info


def _find_duplicates(entries: list[dict]) -> list[dict]:
    dups: list[dict] = []
    seen_dois: dict[str, int] = {}
    for e in entries:
        if e["doi"]:
            norm_doi = e["doi"].lower()
            if norm_doi in seen_dois:
                dups.append({"ref_a": seen_dois[norm_doi], "ref_b": e["num"], "reason": f"duplicate DOI {norm_doi}"})
            else:
                seen_dois[norm_doi] = e["num"]

    for i in range(len(entries)):
        for j in range(i + 1, len(entries)):
            a, b = entries[i], entries[j]
            if a["doi"] and b["doi"] and a["doi"].lower() == b["doi"].lower():
                continue
            ratio = difflib.SequenceMatcher(None, a["raw"].lower()[:180], b["raw"].lower()[:180]).ratio()
            if ratio >= 0.88:
                dups.append({"ref_a": a["num"], "ref_b": b["num"], "reason": f"high text similarity ({ratio:.2f})"})
    return dups


def _verify_crossref(entry: dict) -> dict | None:
    if entry["doi"]:
        url = f"https://api.crossref.org/works/{urllib.parse.quote(entry['doi'], safe='')}"
        data = _http_get_json(url)
        if data and "message" in data:
            return data["message"]

    query = urllib.parse.quote(entry["raw"][:220])
    url = f"https://api.crossref.org/works?query.bibliographic={query}&rows=1"
    data = _http_get_json(url)
    if data and data.get("message", {}).get("items"):
        return data["message"]["items"][0]
    return None


def _classify_pubmed_status(pub_types: list[str]) -> tuple[str, bool]:
    lower_pts = [pt.lower().strip() for pt in pub_types]
    if any(pt == "retracted publication" for pt in lower_pts):
        return "retracted_publication", True
    if any("retraction of publication" in pt or "retraction notice" in pt for pt in lower_pts):
        return "retraction_notice", False
    if any("expression of concern" in pt for pt in lower_pts):
        return "expression_of_concern", False
    if any("erratum" in pt or "corrected and republished" in pt for pt in lower_pts):
        return "correction", False
    return "normal", False


def _verify_pubmed(entry: dict, doi: str | None) -> dict:
    result = {
        "pmid": entry["pmid"],
        "fetched": False,
        "publication_status": "unknown",
        "retracted": False,
        "pub_types": [],
        "abstract": None,
    }
    pmid = entry["pmid"]

    if not pmid and doi:
        term = urllib.parse.quote(f"{doi}[DOI]")
        es = _http_get_json(f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&term={term}&retmode=json")
        if es and es.get("esearchresult", {}).get("idlist"):
            pmid = es["esearchresult"]["idlist"][0]

    if not pmid:
        # Fallback: search by title-like substring
        snippet = re.sub(r"[^A-Za-z0-9\s]", " ", entry["raw"])
        words = [w for w in snippet.split() if len(w) > 3][:12]
        if words:
            term = urllib.parse.quote(" ".join(words))
            es = _http_get_json(f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&term={term}&retmode=json&retmax=1")
            if es and es.get("esearchresult", {}).get("idlist"):
                pmid = es["esearchresult"]["idlist"][0]

    if not pmid:
        return result

    result["pmid"] = pmid
    xml_text = _http_get_text(f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&id={pmid}&retmode=xml")
    if not xml_text:
        return result

    try:
        root = ET.fromstring(xml_text)
        pub_types = [pt.text.strip() for pt in root.findall(".//PublicationType") if pt.text]
        result["fetched"] = True
        result["pub_types"] = pub_types
        pub_status, is_retracted = _classify_pubmed_status(pub_types)
        result["publication_status"] = pub_status
        result["retracted"] = is_retracted
        abs_parts = ["".join(ab.itertext()).strip() for ab in root.findall(".//Abstract/AbstractText")]
        if abs_parts:
            result["abstract"] = " ".join(abs_parts)[:1600]
    except ET.ParseError:
        pass
    return result


def _check_online_reachable() -> bool:
    data = _http_get_json("https://api.crossref.org/works?rows=1", timeout=6)
    return data is not None


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit manuscript references locally and online via CrossRef + PubMed.")
    parser.add_argument("manuscript_md", help="Path to unpacked manuscript.md")
    parser.add_argument("--out", help="Output JSON path (defaults to reference_audit.json beside manuscript.md)")
    parser.add_argument("--offline", action="store_true", help="Skip online CrossRef/PubMed verification.")
    parser.add_argument("--max-online", type=int, default=80, help="Maximum references to verify online (default: 80).")
    args = parser.parse_args()

    md_path = Path(args.manuscript_md).resolve()
    md_text = md_path.read_text(encoding="utf-8")
    body_paras, ref_paras = _split_body_and_references(md_text)
    entries = _parse_reference_entries(ref_paras)
    appearance_order, contexts, style_info = _extract_in_text_citations(body_paras)

    ref_nums = {e["num"] for e in entries}
    cited_nums = set(appearance_order)

    if style_info["mode"] == "numeric":
        missing_in_list = sorted(cited_nums - ref_nums)
        uncited_in_text = sorted(ref_nums - cited_nums)
        out_of_order: list[dict] = []
        max_seen = 0
        for n in appearance_order:
            if n < max_seen:
                out_of_order.append({"ref_num": n, "first_cited_after": max_seen, "pids": contexts.get(n, [])[:3]})
            else:
                max_seen = n
    else:
        missing_in_list = []
        uncited_in_text = []
        out_of_order = []

    duplicates = _find_duplicates(entries)

    online_status = "offline_requested"
    online_results: list[dict] = []
    retracted_alerts: list[dict] = []
    notice_alerts: list[dict] = []

    attempted = 0
    verified_count = 0
    failed_count = 0
    abstract_count = 0

    if not args.offline and entries:
        if not _check_online_reachable():
            online_status = "offline_unreachable"
        else:
            online_status = "online_completed"
            target_entries = entries[: args.max_online]
            attempted = len(target_entries)
            for idx, entry in enumerate(target_entries):
                cr = _verify_crossref(entry)
                matched_doi = entry["doi"]
                matched_title = None
                cr_status = "normal" if cr else "unknown"
                retraction_note = None

                if cr:
                    matched_doi = cr.get("DOI") or matched_doi
                    titles = cr.get("title") or []
                    matched_title = titles[0] if titles else None
                    rel = cr.get("relation", {})
                    if "is-retracted-by" in rel:
                        cr_status = "retracted_publication"
                        retraction_note = "CrossRef relation: is-retracted-by"
                    else:
                        for upd in cr.get("update-to", []):
                            utype = str(upd.get("type", "")).lower()
                            if "retract" in utype:
                                cr_status = "retraction_notice"
                                retraction_note = f"CrossRef update-to: {upd.get('type')}"
                                break
                            if "expression" in utype or "concern" in utype:
                                cr_status = "expression_of_concern"
                                retraction_note = f"CrossRef update-to: {upd.get('type')}"
                                break
                            if "errat" in utype or "correct" in utype:
                                cr_status = "correction"
                                retraction_note = f"CrossRef update-to: {upd.get('type')}"

                pm = _verify_pubmed(entry, matched_doi)
                actually_verified = bool(cr is not None or pm["fetched"])

                # Determine canonical publication_status (retracted_publication takes precedence)
                pub_status = "unknown"
                if actually_verified:
                    if cr_status == "retracted_publication" or pm["publication_status"] == "retracted_publication":
                        pub_status = "retracted_publication"
                    elif pm["publication_status"] in ("retraction_notice", "expression_of_concern", "correction"):
                        pub_status = pm["publication_status"]
                    elif cr_status in ("retraction_notice", "expression_of_concern", "correction"):
                        pub_status = cr_status
                    else:
                        pub_status = "normal"

                is_retracted = pub_status == "retracted_publication"
                if pm["publication_status"] != "normal" and pm["pub_types"] and not retraction_note:
                    retraction_note = f"PubMed PublicationType: {', '.join(pm['pub_types'])}"

                if not actually_verified:
                    status = "failed"
                    failed_count += 1
                else:
                    verified_count += 1
                    if pm["abstract"]:
                        abstract_count += 1
                    if is_retracted:
                        status = "retracted"
                        retracted_alerts.append({
                            "ref_num": entry["num"],
                            "pid": entry["pid"],
                            "doi": matched_doi,
                            "pmid": pm["pmid"],
                            "publication_status": pub_status,
                            "note": retraction_note,
                            "cited_in": contexts.get(entry["num"], []),
                        })
                    elif pub_status in ("retraction_notice", "expression_of_concern", "correction"):
                        status = pub_status
                        notice_alerts.append({
                            "ref_num": entry["num"],
                            "pid": entry["pid"],
                            "doi": matched_doi,
                            "pmid": pm["pmid"],
                            "publication_status": pub_status,
                            "note": retraction_note,
                            "cited_in": contexts.get(entry["num"], []),
                        })
                    else:
                        status = "verified"

                online_results.append({
                    "ref_num": entry["num"],
                    "pid": entry["pid"],
                    "status": status,
                    "publication_status": pub_status,
                    "doi": matched_doi,
                    "pmid": pm["pmid"],
                    "matched_title": matched_title,
                    "is_retracted": is_retracted,
                    "retraction_note": retraction_note,
                    "abstract": pm["abstract"],
                    "cited_in_pids": contexts.get(entry["num"], []),
                })
                # Polite pacing for NCBI E-utilities (<= 3 req/sec without API key)
                if idx < len(target_entries) - 1:
                    time.sleep(0.35)

    online_counts = {
        "total_entries": len(entries),
        "attempted": attempted,
        "verified": verified_count,
        "failed": failed_count,
        "unattempted": max(0, len(entries) - attempted),
        "abstract_fetched": abstract_count,
    }

    report = {
        "manuscript_md": str(md_path),
        "reference_count": len(entries),
        "cited_unique_count": len(cited_nums),
        "citation_style": style_info,
        "structural_audit": {
            "missing_in_reference_list": missing_in_list,
            "uncited_in_text": uncited_in_text,
            "out_of_order_first_appearance": out_of_order,
            "duplicate_references": duplicates,
        },
        "online_status": online_status,
        "online_counts": online_counts,
        "retracted_alerts": retracted_alerts,
        "notice_alerts": notice_alerts,
        "online_results": online_results,
    }

    out_path = Path(args.out).resolve() if args.out else md_path.parent / "reference_audit.json"
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps({
        "status": "ok",
        "audit_json": str(out_path),
        "reference_count": len(entries),
        "citation_mode": style_info["mode"],
        "missing_in_list": len(missing_in_list),
        "uncited_in_text": len(uncited_in_text),
        "out_of_order": len(out_of_order),
        "duplicates": len(duplicates),
        "online_status": online_status,
        "online_counts": online_counts,
        "retracted_alerts": len(retracted_alerts),
        "notice_alerts": len(notice_alerts),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
