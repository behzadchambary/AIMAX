import tempfile
import unittest
from pathlib import Path

from titan_core.audit_corpus import audit_corpus


class TitanCorpusAuditTests(unittest.TestCase):
    def test_bilingual_coverage_and_duplicate_detection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "fa.txt").write_text("سلام دنیا\nاین یک نمونه فارسی است\nسلام دنیا\n", encoding="utf-8")
            (root / "en.md").write_text("Hello world\nThis is an English sample\n", encoding="utf-8")
            report = audit_corpus(root)
            self.assertEqual(report["file_count"], 2)
            self.assertGreater(report["script_characters"]["persian_arabic"], 0)
            self.assertGreater(report["script_characters"]["latin_english"], 0)
            self.assertEqual(report["duplicate_line_count"], 1)
            self.assertEqual(report["nonempty_line_count"], 5)

    def test_rejects_missing_or_non_utf8_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.txt"
            path.write_bytes(b"\xff\xfe\xff")
            with self.assertRaises(UnicodeDecodeError):
                audit_corpus(path)


if __name__ == "__main__":
    unittest.main()