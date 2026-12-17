import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "skills" / "peer-review" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import audit_references as ar


class TestAuditReferences(unittest.TestCase):
    def test_numbered_references_heading_is_recognized(self):
        md = (
            "## [P001] 1. Introduction\n\n"
            "[P002] (引言部分第 1 段) Previous studies reported this finding [1, 2].\n\n"
            "## [P003] 6. References\n\n"
            "[P004] (参考文献第 1 条) 1. Alpha A. Study one. J Med. 2020;1:1-5.\n\n"
            "[P005] (参考文献第 2 条) 2. Beta B. Study two. J Med. 2021;2:6-10.\n"
        )
        body, refs = ar._split_body_and_references(md)
        entries = ar._parse_reference_entries(refs)
        self.assertEqual(len(entries), 2)
        self.assertEqual([e["num"] for e in entries], [1, 2])

    def test_parentheses_superscript_and_table_citations_are_extracted_without_unit_false_positives(self):
        md = (
            "## [P001] Introduction\n\n"
            "[P002] (引言部分第 1 段) Area was 10 m^{2} and volume 5 cm^{3}. First claim (1).\n\n"
            "[P003] (引言部分第 2 段) Second claim confirmed. ^{3}\n\n"
            "<!-- TABLE 1: tables/table_01.md -->\n"
            "| Study | Notes |\n"
            "| --- | --- |\n"
            "| Prior cohort | See ref [4] |\n\n"
            "## [P004] References\n\n"
            "[P005] (参考文献第 1 条) 1. Ref One. 2020.\n"
            "[P006] (参考文献第 2 条) 2. Ref Two (truly uncited). 2020.\n"
            "[P007] (参考文献第 3 条) 3. Ref Three. 2021.\n"
            "[P008] (参考文献第 4 条) 4. Ref Four in table only. 2022.\n"
        )
        body, refs = ar._split_body_and_references(md)
        entries = ar._parse_reference_entries(refs)
        order, contexts, style_info = ar._extract_in_text_citations(body)
        self.assertEqual(style_info["mode"], "numeric")
        # 1 (parentheses), 3 (superscript), 4 (table) found; 2 (m^{2}) MUST NOT be treated as citation [2]
        self.assertEqual(sorted(order), [1, 3, 4])
        self.assertIn(4, contexts)

    def test_author_year_citation_style_degrades_gracefully_without_false_uncited_flood(self):
        md = (
            "## [P001] Introduction\n\n"
            "[P002] (引言部分第 1 段) Prior work (Smith et al., 2020; Jones & Lee, 2021) demonstrated this effect.\n\n"
            "## [P003] References\n\n"
            "[P004] (参考文献第 1 条) Smith A, Doe B. Effect of X. Nature. 2020.\n"
            "[P005] (参考文献第 2 条) Jones C, Lee D. Replication of X. Science. 2021.\n"
        )
        body, refs = ar._split_body_and_references(md)
        order, contexts, style_info = ar._extract_in_text_citations(body)
        self.assertEqual(style_info["mode"], "author_year_or_unsupported")
        self.assertEqual(order, [])

    def test_pubmed_distinguishes_retracted_paper_vs_notice_vs_eoc(self):
        xml_retracted = (
            "<PubmedArticleSet><PubmedArticle><MedlineCitation><Article>"
            "<PublicationTypeList>"
            "<PublicationType>Journal Article</PublicationType>"
            "<PublicationType>Retracted Publication</PublicationType>"
            "</PublicationTypeList>"
            "<Abstract><AbstractText>Original flawed study.</AbstractText></Abstract>"
            "</Article></MedlineCitation></PubmedArticle></PubmedArticleSet>"
        )
        xml_notice = (
            "<PubmedArticleSet><PubmedArticle><MedlineCitation><Article>"
            "<PublicationTypeList>"
            "<PublicationType>Retraction of Publication</PublicationType>"
            "</PublicationTypeList>"
            "</Article></MedlineCitation></PubmedArticle></PubmedArticleSet>"
        )
        xml_eoc = (
            "<PubmedArticleSet><PubmedArticle><MedlineCitation><Article>"
            "<PublicationTypeList>"
            "<PublicationType>Journal Article</PublicationType>"
            "<PublicationType>Expression of Concern</PublicationType>"
            "</PublicationTypeList>"
            "</Article></MedlineCitation></PubmedArticle></PubmedArticleSet>"
        )

        entry = {"num": 1, "pid": "P010", "raw": "Test ref PMID: 123456", "doi": None, "pmid": "123456", "year": 2020}

        with mock.patch.object(ar, "_http_get_text", return_value=xml_retracted):
            res = ar._verify_pubmed(entry, None)
            self.assertTrue(res["fetched"])
            self.assertEqual(res["publication_status"], "retracted_publication")
            self.assertTrue(res["retracted"])

        with mock.patch.object(ar, "_http_get_text", return_value=xml_notice):
            res = ar._verify_pubmed(entry, None)
            self.assertTrue(res["fetched"])
            self.assertEqual(res["publication_status"], "retraction_notice")
            self.assertFalse(res["retracted"])

        with mock.patch.object(ar, "_http_get_text", return_value=xml_eoc):
            res = ar._verify_pubmed(entry, None)
            self.assertTrue(res["fetched"])
            self.assertEqual(res["publication_status"], "expression_of_concern")
            self.assertFalse(res["retracted"])

    def test_network_failure_with_existing_pmid_must_report_zero_verified(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            md_path = td_path / "manuscript.md"
            md_path.write_text(
                "## [P001] Introduction\n\n"
                "[P002] (引言部分第 1 段) Claim [1].\n\n"
                "## [P003] References\n\n"
                "[P004] (参考文献第 1 条) 1. Smith A. Study. 2020. PMID: 99999999\n",
                encoding="utf-8",
            )
            out_json = td_path / "audit.json"

            # Entry point reachable, but per-entry CrossRef & PubMed fetches fail
            with mock.patch.object(ar, "_check_online_reachable", return_value=True), \
                 mock.patch.object(ar, "_http_get_json", return_value=None), \
                 mock.patch.object(ar, "_http_get_text", return_value=None), \
                 mock.patch.object(sys, "argv", ["audit_references.py", str(md_path), "--out", str(out_json)]):
                ar.main()

            report = json.loads(out_json.read_text(encoding="utf-8"))
            counts = report["online_counts"]
            self.assertEqual(counts["verified"], 0)
            self.assertEqual(counts["failed"], 1)
            self.assertEqual(report["online_results"][0]["status"], "failed")


if __name__ == "__main__":
    unittest.main()
