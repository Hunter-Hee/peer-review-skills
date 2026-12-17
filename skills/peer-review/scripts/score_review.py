#!/usr/bin/env python3
"""Deterministic 100-point peer-review scoring engine.

Applies:
- Axis budgets: methodology (35) + data-integrity (35) + results-claims (30) = 100; references = 0 (record-only).
- Severity weights: FATAL (-8), MAJOR (-3), MINOR (-1), ADVISORY (0), VERIFY (0).
- Cross-axis deduplication by dedup_key (keeps highest-severity instance, zeroes duplicates).
- Per-axis MINOR cap (-5) and per-(axis, rule_id) MAJOR cap (-9) ONLY for repetitive omission rules
  (independent data contradictions like D3 are NOT capped); axis floor = 0.
- Fatal Override: any FATAL finding forces risk_tier to High Risk regardless of numeric score.
- Retracted reference alerts: highlighted at top level even though references deduct 0 points.

Zero third-party dependencies (Python 3 standard library only).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

AXIS_MAX = {
    "methodology": 35,
    "data-integrity": 35,
    "results-claims": 30,
    "references": 0,
}

SEVERITY_WEIGHT = {
    "FATAL": 8,
    "MAJOR": 3,
    "MINOR": 1,
    "ADVISORY": 0,
    "VERIFY": 0,
}

SEVERITY_RANK = {
    "FATAL": 4,
    "MAJOR": 3,
    "MINOR": 2,
    "VERIFY": 1,
    "ADVISORY": 0,
}

MINOR_CAP_PER_AXIS = 5
MINOR_CAP_TOTAL = 10
MAJOR_CAP_PER_OMISSION_RULE = 9

# Only repetitive omission rules carry a per-rule MAJOR cap so multiple missing details
# (e.g., 5 missing antibody dilutions) don't wipe out an axis; independent data contradictions
# (D1-D5) and statistical/interpretation errors are deducted in full.
OMISSION_CAP_RULES = {"A2.2", "B2.2", "B3.2", "C2.1", "R1.1", "R2.1"}

VALID_COVERAGE = {"checked", "partial", "not_checked"}


def score_findings(findings: list[dict], axis_coverage: dict[str, str] | None = None) -> dict:
    coverage_map: dict[str, str] = {}
    for ax in AXIS_MAX:
        val = (axis_coverage or {}).get(ax, "checked")
        val = str(val).strip().lower()
        coverage_map[ax] = val if val in VALID_COVERAGE else "checked"

    # Step 1: Cross-axis deduplication by dedup_key (keep highest severity; tie-break by first appearance)
    winner_by_key: dict[str, int] = {}
    for idx, f in enumerate(findings):
        key = (f.get("dedup_key") or "").strip().lower()
        if not key:
            continue
        sev = (f.get("severity") or "ADVISORY").upper()
        if key not in winner_by_key:
            winner_by_key[key] = idx
        else:
            prev_idx = winner_by_key[key]
            prev_sev = (findings[prev_idx].get("severity") or "ADVISORY").upper()
            if SEVERITY_RANK.get(sev, 0) > SEVERITY_RANK.get(prev_sev, 0):
                winner_by_key[key] = idx

    axis_deductions = {axis: 0 for axis in AXIS_MAX}
    axis_minor_used = {axis: 0 for axis in AXIS_MAX}
    total_minor_used = 0
    rule_major_used: dict[tuple[str, str], int] = {}
    severity_counts = {s: 0 for s in SEVERITY_WEIGHT}
    fatal_findings: list[dict] = []
    retracted_ref_alerts: list[dict] = []
    retracted_evidence_alerts: list[dict] = []
    processed: list[dict] = []

    for idx, f in enumerate(findings):
        axis = (f.get("axis") or "").strip().lower()
        if axis not in AXIS_MAX:
            raise ValueError(f"Unknown axis '{axis}' in finding #{idx + 1}. Expected one of {list(AXIS_MAX.keys())}")
        sev = (f.get("severity") or "ADVISORY").upper()
        if sev not in SEVERITY_WEIGHT:
            raise ValueError(f"Unknown severity '{sev}' in finding #{idx + 1}. Expected one of {list(SEVERITY_WEIGHT.keys())}")

        rule_id = (f.get("rule_id") or "UNSPECIFIED").strip().upper()
        key = (f.get("dedup_key") or "").strip().lower()
        is_duplicate = bool(key) and winner_by_key.get(key) != idx

        deduction = 0
        capped = False
        cap_note = None

        if is_duplicate:
            cap_note = f"deduplicated (already counted under key '{key}')"
        elif axis == "references":
            deduction = 0
            cap_note = "references axis is record-only (0 deduction)"
        else:
            raw_ded = SEVERITY_WEIGHT[sev]
            if sev == "MINOR":
                rem_axis = max(0, MINOR_CAP_PER_AXIS - axis_minor_used[axis])
                rem_total = max(0, MINOR_CAP_TOTAL - total_minor_used)
                deduction = min(raw_ded, rem_axis, rem_total)
                axis_minor_used[axis] += deduction
                total_minor_used += deduction
                if deduction < raw_ded:
                    capped = True
                    cap_note = (
                        f"capped at -{MINOR_CAP_TOTAL} total MINOR limit"
                        if rem_total < rem_axis
                        else f"capped at -{MINOR_CAP_PER_AXIS} MINOR limit on {axis}"
                    )
            elif sev == "MAJOR" and rule_id in OMISSION_CAP_RULES:
                rk = (axis, rule_id)
                used = rule_major_used.get(rk, 0)
                remaining = max(0, MAJOR_CAP_PER_OMISSION_RULE - used)
                deduction = min(raw_ded, remaining)
                rule_major_used[rk] = used + deduction
                if deduction < raw_ded:
                    capped = True
                    cap_note = f"capped at -{MAJOR_CAP_PER_OMISSION_RULE} MAJOR omission limit for rule {rule_id}"
            else:
                deduction = raw_ded

            axis_deductions[axis] += deduction

        if not is_duplicate:
            severity_counts[sev] += 1
            if sev == "FATAL":
                fatal_findings.append({
                    "axis": axis,
                    "rule_id": rule_id,
                    "location": f.get("location") or f.get("anchor") or "",
                    "finding": f.get("finding", ""),
                })

        if f.get("is_retracted_ref"):
            alert_obj = {
                "location": f.get("location") or f.get("anchor") or "",
                "finding": f.get("finding", ""),
                "publication_status": f.get("publication_status") or "retracted_publication",
            }
            retracted_ref_alerts.append(alert_obj)
            if (
                alert_obj["publication_status"] == "retracted_publication"
                and not f.get("is_discussing_retraction_only")
            ):
                retracted_evidence_alerts.append(alert_obj)

        item = dict(f)
        item["axis"] = axis
        item["severity"] = sev
        item["deduplicated"] = is_duplicate
        item["deduction"] = deduction
        item["capped"] = capped
        if cap_note:
            item["score_note"] = cap_note
        processed.append(item)

    scored_axes = ("methodology", "data-integrity", "results-claims")
    is_partial_review = any(coverage_map[a] != "checked" for a in scored_axes)

    axis_scores: dict[str, dict] = {}
    raw_total_score = 0
    for axis, max_pts in AXIS_MAX.items():
        cov = coverage_map[axis]
        if cov == "not_checked":
            axis_scores[axis] = {
                "score": None,
                "max_score": max_pts,
                "deducted": None,
                "coverage": cov,
            }
        elif max_pts == 0:
            axis_scores[axis] = {
                "score": None,
                "max_score": 0,
                "deducted": 0,
                "coverage": cov,
                "note": "record-only",
            }
        else:
            actual_ded = min(max_pts, axis_deductions[axis])
            score = max(0, max_pts - actual_ded)
            axis_scores[axis] = {
                "score": score,
                "max_score": max_pts,
                "deducted": actual_ded,
                "coverage": cov,
            }
            raw_total_score += score

    fatal_count = len(fatal_findings)
    major_count = severity_counts["MAJOR"]
    fatal_override = fatal_count > 0

    # Severity-based Score Ceiling so minor issues never outweigh major/fatal flaws
    # and score bands align strictly with risk tiers (90-100 Low, 60-89 Medium, 0-59 High).
    score_ceiling: int | None = None
    ceiling_reason: str | None = None
    if fatal_count >= 1:
        score_ceiling = 59
        ceiling_reason = f"因存在 {fatal_count} 项致命缺陷，综合评分封顶 59 分"
    elif major_count >= 6:
        score_ceiling = 59
        ceiling_reason = f"因存在 {major_count} 项独立重大问题（≥6 项），综合评分封顶 59 分"
    elif major_count >= 3:
        score_ceiling = 74
        ceiling_reason = f"因存在 {major_count} 项独立重大问题（3–5 项），综合评分封顶 74 分"
    elif major_count >= 1:
        score_ceiling = 84
        ceiling_reason = f"因存在 {major_count} 项独立重大问题，综合评分封顶 84 分"
    elif len(retracted_evidence_alerts) >= 1:
        score_ceiling = 84
        ceiling_reason = f"因存在 {len(retracted_evidence_alerts)} 条已撤稿论文引用，综合评分封顶 84 分"

    if is_partial_review:
        total_score = None
        ceiling_applied = False
        if fatal_override or major_count >= 6:
            risk_tier = "高风险（局部核查已检出严重问题）"
            recommendation = "暂缓送审，建议先由学术编辑复核已检出的严重问题，并补全其余维度核查。"
        elif major_count >= 1 or len(retracted_evidence_alerts) >= 1:
            risk_tier = "中风险（局部核查）"
            recommendation = "本次为局部核查，请先处理已检出的重大/撤稿问题，并补全未纳入维度后再决定是否送审。"
        else:
            risk_tier = "局部核查（未覆盖全稿）"
            recommendation = "本次仅完成部分维度核查，不构成整稿放行结论；请补全未纳入维度后再评估。"
    else:
        total_score = min(raw_total_score, score_ceiling) if score_ceiling is not None else raw_total_score
        ceiling_applied = score_ceiling is not None and raw_total_score > score_ceiling
        if fatal_override:
            risk_tier = "高风险（存在致命缺陷）"
            recommendation = "暂缓送审，建议由学术编辑优先复核致命缺陷并决定退修或退稿。"
        elif total_score < 60:
            risk_tier = "高风险"
            recommendation = "暂缓送审，稿件存在较多独立重大问题，建议先退回作者大修或澄清核心数据。"
        elif total_score < 90:
            risk_tier = "中风险"
            recommendation = "建议在送审前先请作者补充或澄清已检出的重大问题与待核实事项。"
        else:
            risk_tier = "低风险"
            recommendation = "核心方法、数据与结论未见重大硬伤，可按常规流程推进，常规小问题可在修稿阶段一并完善。"

    return {
        "total_score": total_score,
        "raw_total_score": None if is_partial_review else raw_total_score,
        "max_score": 100,
        "is_partial_review": is_partial_review,
        "axis_coverage": coverage_map,
        "score_ceiling": score_ceiling,
        "ceiling_applied": ceiling_applied,
        "ceiling_reason": ceiling_reason,
        "risk_tier": risk_tier,
        "recommendation": recommendation,
        "fatal_override": fatal_override,
        "axis_scores": axis_scores,
        "severity_counts": severity_counts,
        "fatal_findings": fatal_findings,
        "retracted_ref_alerts": retracted_ref_alerts,
        "processed_findings": processed,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Compute deterministic 100-point peer-review QA score.")
    parser.add_argument("findings_json", help="Path to JSON file containing a list of findings (or {\"findings\": [...]}).")
    parser.add_argument("--out", help="Output path for score_summary.json (defaults to score_summary.json beside input).")
    args = parser.parse_args()

    in_path = Path(args.findings_json).resolve()
    raw = json.loads(in_path.read_text(encoding="utf-8"))
    if isinstance(raw, dict) and "findings" in raw:
        findings = raw["findings"]
        axis_coverage = raw.get("axis_coverage")
    else:
        findings = raw
        axis_coverage = None
    if not isinstance(findings, list):
        raise ValueError("Input JSON must be a list of findings or an object with a 'findings' list.")

    summary = score_findings(findings, axis_coverage=axis_coverage)
    out_path = Path(args.out).resolve() if args.out else in_path.parent / "score_summary.json"
    out_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps({
        "status": "ok",
        "score_summary_json": str(out_path),
        "total_score": summary["total_score"],
        "is_partial_review": summary["is_partial_review"],
        "score_ceiling": summary["score_ceiling"],
        "ceiling_reason": summary["ceiling_reason"],
        "risk_tier": summary["risk_tier"],
        "recommendation": summary["recommendation"],
        "fatal_override": summary["fatal_override"],
        "axis_scores": summary["axis_scores"],
        "severity_counts": summary["severity_counts"],
        "retracted_ref_alerts": len(summary["retracted_ref_alerts"]),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
