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
    """Return (body_paragraphs, ref_paragraphs) as lists of (pid, text)."""
    lines = md_text.splitlines()
    body_paras: list[tuple[str, str]] = []
    ref_paras: list[tuple[str, str]] = []
    in_refs = False

    for line in lines:
        m_head = re.match(r"^#+\s+\[(P\d+)\]\s+(.*)$", line)
        if m_head:
            pid, title = m_head.group(1), m_head.group(2).strip()
            if re.match(r"^(references?|bibliography)\b", title, re.IGNORECASE):
                in_refs = True
                continue
            elif in_refs and re.match(r"^(figure\s+legends?|tables?|supplementary|appendix)\b", title, re.IGNORECASE):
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
            if in_refs:
                ref_paras.append((pid, text))
            else:
                body_paras.append((pid, text))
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


def _extract_in_text_citations(body_paras: list[tuple[str, str]]) -> tuple[list[int], dict[int, list[str]]]:
    appearance_order: list[int] = []
    seen: set[int] = set()
    contexts: dict[int, list[str]] = {}

    # Match bracketed numeric citations like [1], [1, 2], [1-4], [2,5-7]
    bracket_re = re.compile(r"\[(\d+(?:\s*[-–—,;\s]\s*\d+)*)\]")
    for pid, text in body_paras:
        for m in bracket_re.finditer(text):
            nums = _expand_citation_group(m.group(1))
            for n in nums:
                if n not in seen:
                    seen.add(n)
                    appearance_order.append(n)
                contexts.setdefault(n, [])
                if pid not in contexts[n]:
                    contexts[n].append(pid)
    return appearance_order, contexts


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


def _verify_pubmed(entry: dict, doi: str | None) -> dict:
    result = {"pmid": entry["pmid"], "retracted": False, "pub_types": [], "abstract": None}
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
        result["pub_types"] = pub_types
        lower_pts = [pt.lower() for pt in pub_types]
        if any("retract" in pt or "expression of concern" in pt for pt in lower_pts):
            result["retracted"] = True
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
    appearance_order, contexts = _extract_in_text_citations(body_paras)

    ref_nums = {e["num"] for e in entries}
    cited_nums = set(appearance_order)

    missing_in_list = sorted(cited_nums - ref_nums)
    uncited_in_text = sorted(ref_nums - cited_nums)

    out_of_order: list[dict] = []
    max_seen = 0
    for n in appearance_order:
        if n < max_seen:
            out_of_order.append({"ref_num": n, "first_cited_after": max_seen, "pids": contexts.get(n, [])[:3]})
        else:
            max_seen = n

    duplicates = _find_duplicates(entries)

    online_status = "offline_requested"
    online_results: list[dict] = []
    retracted_alerts: list[dict] = []

    if not args.offline and entries:
        if not _check_online_reachable():
            online_status = "offline_unreachable"
        else:
            online_status = "online_completed"
            for idx, entry in enumerate(entries[: args.max_online]):
                cr = _verify_crossref(entry)
                matched_doi = entry["doi"]
                matched_title = None
                cr_retracted = False
                retraction_note = None

                if cr:
                    matched_doi = cr.get("DOI") or matched_doi
                    titles = cr.get("title") or []
                    matched_title = titles[0] if titles else None
                    # Check CrossRef update-to / relation for retractions
                    for upd in cr.get("update-to", []):
                        if "retract" in str(upd.get("type", "")).lower():
                            cr_retracted = True
                            retraction_note = f"CrossRef update-to: {upd.get('type')}"
                    rel = cr.get("relation", {})
                    if "is-retracted-by" in rel:
                        cr_retracted = True
                        retraction_note = "CrossRef relation: is-retracted-by"

                pm = _verify_pubmed(entry, matched_doi)
                is_retracted = cr_retracted or pm["retracted"]
                if pm["retracted"] and not retraction_note:
                    retraction_note = f"PubMed PublicationType: {', '.join(pm['pub_types'])}"

                status = "verified" if (cr or pm["pmid"]) else "not_found"
                if is_retracted:
                    status = "retracted"
                    retracted_alerts.append({
                        "ref_num": entry["num"],
                        "pid": entry["pid"],
                        "doi": matched_doi,
                        "pmid": pm["pmid"],
                        "note": retraction_note,
                        "cited_in": contexts.get(entry["num"], []),
                    })

                online_results.append({
                    "ref_num": entry["num"],
                    "pid": entry["pid"],
                    "status": status,
                    "doi": matched_doi,
                    "pmid": pm["pmid"],
                    "matched_title": matched_title,
                    "is_retracted": is_retracted,
                    "retraction_note": retraction_note,
                    "abstract": pm["abstract"],
                    "cited_in_pids": contexts.get(entry["num"], []),
                })
                # Polite pacing for NCBI E-utilities (<= 3 req/sec without API key)
                if idx < len(entries) - 1:
                    time.sleep(0.35)

    report = {
        "manuscript_md": str(md_path),
        "reference_count": len(entries),
        "cited_unique_count": len(cited_nums),
        "structural_audit": {
            "missing_in_reference_list": missing_in_list,
            "uncited_in_text": uncited_in_text,
            "out_of_order_first_appearance": out_of_order,
            "duplicate_references": duplicates,
        },
        "online_status": online_status,
        "retracted_alerts": retracted_alerts,
        "online_results": online_results,
    }

    out_path = Path(args.out).resolve() if args.out else md_path.parent / "reference_audit.json"
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps({
        "status": "ok",
        "audit_json": str(out_path),
        "reference_count": len(entries),
        "missing_in_list": len(missing_in_list),
        "uncited_in_text": len(uncited_in_text),
        "out_of_order": len(out_of_order),
        "duplicates": len(duplicates),
        "online_status": online_status,
        "retracted_alerts": len(retracted_alerts),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
