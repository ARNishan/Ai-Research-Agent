# tests/test_document_reader.py
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import tools.document_reader as dr
from tests.pdf_factory import make_pdf


class DocumentReaderTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        p = patch.object(dr, "DOCS_DIR", self.dir)
        p.start()
        self.addCleanup(p.stop)
        make_pdf(
            self.dir / "sample.pdf",
            ["Invoice total is 12600 BDT", "Project codename is Falcon-7", "Third page"],
        )

    def test_list_documents(self):
        self.assertIn("sample.pdf", dr.list_documents())

    def test_read_all_pages(self):
        out = dr.read_pdf("sample.pdf")
        for expected in ("[Page 1]", "12600", "Falcon-7", "[Page 3]"):
            self.assertIn(expected, out)

    def test_page_range(self):
        out = dr.read_pdf("sample.pdf", start_page=2, end_page=2)
        self.assertIn("Falcon-7", out)
        self.assertNotIn("12600", out)

    def test_missing_file(self):
        self.assertIn("not found", dr.read_pdf("nope.pdf"))

    def test_path_traversal_rejected(self):
        self.assertIn("outside the documents folder", dr.read_pdf("../outside.pdf"))

    def test_non_pdf_rejected(self):
        self.assertIn("only .pdf", dr.read_pdf("notes.txt"))

    def test_invalid_range(self):
        self.assertIn("invalid page range", dr.read_pdf("sample.pdf", start_page=9))

    def test_truncation_gives_continue_hint(self):
        with patch.object(dr, "MAX_CHARS", 60):
            out = dr.read_pdf("sample.pdf")
        self.assertIn("Continue with read_pdf", out)
        self.assertIn("start_page=2", out)

    def test_corrupt_file(self):
        (self.dir / "bad.pdf").write_bytes(b"this is not a pdf")
        self.assertIn("Error reading PDF", dr.read_pdf("bad.pdf"))

    def test_pdf_without_text(self):
        make_pdf(self.dir / "blank.pdf", [""])
        self.assertIn("No extractable text", dr.read_pdf("blank.pdf"))


if __name__ == "__main__":
    unittest.main()