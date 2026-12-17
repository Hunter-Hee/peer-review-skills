import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "skills" / "peer-review" / "scripts"
UNPACK_SCRIPT = SCRIPTS_DIR / "unpack_docx.py"


def _make_minimal_docx(path: Path, body_xml: str, extra_padding: str = "") -> None:
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        "</Types>"
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        "</Relationships>"
    )
    pad_xml = f"<w:p><w:r><w:t>{extra_padding}</w:t></w:r></w:p>" if extra_padding else ""
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{body_xml}{pad_xml}</w:body>"
        "</w:document>"
    )
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("word/document.xml", doc_xml)


def _run_unpack(*args: str) -> dict:
    proc = subprocess.run(
        [sys.executable, str(UNPACK_SCRIPT), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    return json.loads(proc.stdout)


class TestUnpackDocx(unittest.TestCase):
    def test_single_docx_path_unpacks_directly(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            docx = td_path / "Manuscript_Clean.docx"
            _make_minimal_docx(
                docx,
                "<w:p><w:r><w:t>Introduction</w:t></w:r></w:p>"
                "<w:p><w:r><w:t>Prior work showed effect [1].</w:t></w:r></w:p>",
            )
            out_dir = td_path / "work"
            res = _run_unpack(str(docx), "--out-dir", str(out_dir))
            self.assertEqual(res["status"], "ok")
            self.assertEqual(res["source_stem"], "Manuscript_Clean")
            self.assertTrue((out_dir / "manuscript.md").exists())

    def test_folder_with_multiple_files_requires_confirmation_instead_of_silently_picking_largest(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            folder = td_path / "submission"
            folder.mkdir()
            # Larger old R0 draft vs smaller revised R1 clean draft
            _make_minimal_docx(
                folder / "R0_Original_Draft.docx",
                "<w:p><w:r><w:t>Old draft text.</w:t></w:r></w:p>",
                extra_padding="A" * 5000,
            )
            _make_minimal_docx(
                folder / "R1_Clean_Revision.docx",
                "<w:p><w:r><w:t>New clean revision text.</w:t></w:r></w:p>",
            )
            res = _run_unpack(str(folder), "--out-dir", str(td_path / "work"))
            self.assertEqual(res["status"], "needs_confirmation")
            names = [f["name"] for f in res["files"]]
            self.assertIn("R0_Original_Draft.docx", names)
            self.assertIn("R1_Clean_Revision.docx", names)
            # Must NOT have unpacked R0 silently
            self.assertFalse((td_path / "work" / "manuscript.md").exists())

    def test_folder_with_confirmed_main_and_supp_excludes_old_reports_and_rebuttals(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            folder = td_path / "submission"
            folder.mkdir()
            _make_minimal_docx(
                folder / "R0_Original.docx",
                "<w:p><w:r><w:t>Old text.</w:t></w:r></w:p>",
                extra_padding="B" * 5000,
            )
            _make_minimal_docx(
                folder / "R1_Clean.docx",
                "<w:p><w:r><w:t>Revised manuscript.</w:t></w:r></w:p>",
            )
            _make_minimal_docx(
                folder / "Supplementary_Table_S1.docx",
                "<w:p><w:r><w:t>Supp Table S1 content.</w:t></w:r></w:p>",
            )
            _make_minimal_docx(
                folder / "R0_Original_同行评审质检报告.docx",
                "<w:p><w:r><w:t>Previous QA report.</w:t></w:r></w:p>",
            )
            _make_minimal_docx(
                folder / "Response_to_Reviewers.docx",
                "<w:p><w:r><w:t>Point-by-point response.</w:t></w:r></w:p>",
            )

            # First call without --main must pause and classify hints
            scan = _run_unpack(str(folder), "--out-dir", str(td_path / "work1"))
            self.assertEqual(scan["status"], "needs_confirmation")
            by_name = {f["name"]: f for f in scan["files"]}
            self.assertEqual(by_name["R0_Original_同行评审质检报告.docx"]["suggested_role"], "ignore_old_report")
            self.assertEqual(by_name["Response_to_Reviewers.docx"]["suggested_role"], "response_letter")

            # Second call with explicit --main and --supp unpacks ONLY the confirmed files
            out2 = td_path / "work2"
            res = _run_unpack(
                str(folder),
                "--main",
                "R1_Clean.docx",
                "--supp",
                "Supplementary_Table_S1.docx",
                "--out-dir",
                str(out2),
            )
            self.assertEqual(res["status"], "ok")
            self.assertEqual(res["source_stem"], "R1_Clean")
            inv = json.loads((out2 / "inventory.json").read_text(encoding="utf-8"))
            supp_names = [s["name"] for s in inv["supplementary_files_provided"]]
            self.assertEqual(supp_names, ["Supplementary_Table_S1.docx"])

    def test_superscript_citations_preserved_while_unit_exponents_stay_plain(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            docx = td_path / "Superscript_Paper.docx"
            body = (
                "<w:p><w:r><w:t>Introduction</w:t></w:r></w:p>"
                "<w:p>"
                "<w:r><w:t>BMI was 24 kg/m</w:t></w:r>"
                '<w:r><w:rPr><w:vertAlign w:val="superscript"/></w:rPr><w:t>2</w:t></w:r>'
                "<w:r><w:t> and prior trials reported benefit.</w:t></w:r>"
                '<w:r><w:rPr><w:vertAlign w:val="superscript"/></w:rPr><w:t>1,3-4</w:t></w:r>'
                "</w:p>"
            )
            _make_minimal_docx(docx, body)
            out_dir = td_path / "work"
            res = _run_unpack(str(docx), "--out-dir", str(out_dir))
            self.assertEqual(res["status"], "ok")
            md = (out_dir / "manuscript.md").read_text(encoding="utf-8")
            # Superscript citation marked as ^{1,3-4} while unit exponent kg/m^2 stays safe
            self.assertIn("^{1,3-4}", md)


if __name__ == "__main__":
    unittest.main()
