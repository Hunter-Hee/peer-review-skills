import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "skills" / "peer-review" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import export_docx as ed
import score_review as sr


class TestExportDocx(unittest.TestCase):
    def _export_and_read_xml(self, payload: dict, score_summary: dict) -> str:
        with tempfile.TemporaryDirectory() as td:
            out_path = Path(td) / "report.docx"
            doc_xml = ed.build_document_xml(payload, score_summary)
            ed.write_docx(out_path, doc_xml)
            self.assertTrue(out_path.exists())
            with zipfile.ZipFile(out_path, "r") as zf:
                return zf.read("word/document.xml").decode("utf-8")

    def test_full_report_with_ceiling_and_no_jargon(self):
        findings = [
            {
                "axis": "methodology",
                "severity": "FATAL",
                "rule_id": "A1.1",
                "dedup_key": "fatal-sample",
                "title": "样本量严重不足",
                "criterion": "临床对照研究应说明样本量估算依据。",
                "location": "方法部分第 2 段",
                "quote": "A total of 4 patients were enrolled.",
                "finding": "仅纳入 4 例患者，无法支持组间显著性统计推断。",
            }
        ]
        summary = sr.score_findings(findings)
        payload = {
            "metadata": {
                "manuscript_name": "Demo_Clinical.docx",
                "title": "Demo Study",
                "article_type_cn": "临床研究",
                "inventory_summary": "共 50 段、2 张表格、1 幅图",
                "supplementary_status": "正文未提及补充材料",
            },
            "coverage": ["已完成全部四个维度核查。"],
        }
        xml = self._export_and_read_xml(payload, summary)
        self.assertIn("59 / 100", xml)
        self.assertIn("封顶", xml)
        self.assertIn("处理建议", xml)
        # No internal jargon leaked
        for forbidden in ("dedup_key", "fatal_override", "score_ceiling", "not_checked"):
            self.assertNotIn(forbidden, xml)

    def test_partial_review_report_shows_not_checked_and_no_overall_score(self):
        findings = [
            {
                "axis": "data-integrity",
                "severity": "MAJOR",
                "rule_id": "D3",
                "dedup_key": "table-text-mismatch",
                "title": "正文与表 1 人数不一致",
                "criterion": "正文与表格的核心统计数值必须一致。",
                "location": "结果部分第 1 段与 Table 1",
                "quote": "We enrolled 100 patients.",
                "finding": "正文写 100 例，Table 1 合计 90 例。",
            }
        ]
        summary = sr.score_findings(
            findings,
            axis_coverage={
                "methodology": "not_checked",
                "data-integrity": "checked",
                "results-claims": "not_checked",
                "references": "not_checked",
            },
        )
        payload = {
            "metadata": {
                "manuscript_name": "Partial_Check.docx",
                "title": "Partial Study",
                "article_type_cn": "临床研究",
            },
            "coverage": ["本次仅核查数据可靠性与图文一致性维度。"],
        }
        xml = self._export_and_read_xml(payload, summary)
        self.assertIn("局部核查", xml)
        self.assertIn("未纳入", xml)
        self.assertNotIn("35 / 35", xml)


if __name__ == "__main__":
    unittest.main()
