import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "skills" / "peer-review" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import score_review as sr


def _f(axis: str, severity: str, rule_id: str, dedup_key: str, **extra) -> dict:
    item = {
        "axis": axis,
        "severity": severity,
        "rule_id": rule_id,
        "dedup_key": dedup_key,
        "location": "方法部分第 1 段",
        "finding": f"Finding {dedup_key}",
    }
    item.update(extra)
    return item


class TestScoreReview(unittest.TestCase):
    def test_ten_minors_never_score_lower_than_one_major(self):
        # 12 MINOR findings across 3 axes
        minors = [
            _f("methodology", "MINOR", "A3.1", f"m-meth-{i}") for i in range(4)
        ] + [
            _f("data-integrity", "MINOR", "D4", f"m-data-{i}") for i in range(4)
        ] + [
            _f("results-claims", "MINOR", "E1", f"m-res-{i}") for i in range(4)
        ]
        res_minors = sr.score_findings(minors)

        # 1 single MAJOR finding
        one_major = [_f("data-integrity", "MAJOR", "D3", "single-major-contradiction")]
        res_major = sr.score_findings(one_major)

        # Pure minors capped at -10 total => 90 (低风险)
        self.assertEqual(res_minors["total_score"], 90)
        self.assertEqual(res_minors["risk_tier"], "低风险")

        # 1 MAJOR triggers ceiling <= 84 (中风险)
        self.assertLessEqual(res_major["total_score"], 84)
        self.assertEqual(res_major["risk_tier"], "中风险")
        self.assertGreater(res_minors["total_score"], res_major["total_score"])

    def test_five_independent_majors_cannot_be_low_risk(self):
        five_majors = [
            _f("data-integrity", "MAJOR", "D3", f"contradiction-{i}") for i in range(5)
        ]
        res = sr.score_findings(five_majors)
        self.assertLessEqual(res["total_score"], 74)
        self.assertEqual(res["risk_tier"], "中风险")
        self.assertIsNotNone(res["score_ceiling"])

    def test_six_independent_majors_escalate_to_high_risk(self):
        six_majors = [
            _f("data-integrity", "MAJOR", "D3", f"contradiction-{i}") for i in range(6)
        ]
        res = sr.score_findings(six_majors)
        self.assertLessEqual(res["total_score"], 59)
        self.assertIn("高风险", res["risk_tier"])

    def test_one_fatal_caps_score_at_59_and_high_risk(self):
        one_fatal = [_f("methodology", "FATAL", "A1.1", "fatal-design-flaw")]
        res = sr.score_findings(one_fatal)
        self.assertLessEqual(res["total_score"], 59)
        self.assertTrue(res["fatal_override"])
        self.assertIn("高风险", res["risk_tier"])
        self.assertTrue(res["ceiling_reason"])

    def test_retracted_reference_as_evidence_caps_at_84_medium_risk(self):
        retracted = [
            _f(
                "references",
                "VERIFY",
                "F2",
                "retracted-ref-12",
                is_retracted_ref=True,
                publication_status="retracted_publication",
            )
        ]
        res = sr.score_findings(retracted)
        self.assertLessEqual(res["total_score"], 84)
        self.assertEqual(res["risk_tier"], "中风险")

    def test_partial_axis_coverage_does_not_award_full_marks_or_overall_total(self):
        findings = [_f("data-integrity", "MAJOR", "D3", "table-mismatch")]
        coverage = {
            "methodology": "not_checked",
            "data-integrity": "checked",
            "results-claims": "not_checked",
            "references": "not_checked",
        }
        res = sr.score_findings(findings, axis_coverage=coverage)
        self.assertTrue(res["is_partial_review"])
        self.assertIsNone(res["total_score"])
        self.assertIsNone(res["axis_scores"]["methodology"]["score"])
        self.assertEqual(res["axis_scores"]["methodology"]["coverage"], "not_checked")
        self.assertEqual(res["axis_scores"]["data-integrity"]["coverage"], "checked")


if __name__ == "__main__":
    unittest.main()
