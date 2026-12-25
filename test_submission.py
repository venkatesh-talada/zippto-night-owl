"""Offline submission checks. Mutations are applied to disposable copies only."""

import importlib.util
import shutil
import tempfile
import unittest
from pathlib import Path

from verify_submission import MEMO, REPORT, ROOT, verify


@unittest.skipUnless(importlib.util.find_spec("pypdf"), "Install pypdf for report checks")
class Submission(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for relative in (MEMO, REPORT, Path("Tables.md"), Path("answers.sql")):
            copy = self.root / relative
            copy.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, copy)

    def change(self, filename, before, after):
        path = self.root / filename
        text = (ROOT / filename).read_text(encoding="utf-8")
        self.assertIn(before, text)
        path.write_text(text.replace(before, after, 1), encoding="utf-8")

    def test_published_answers_and_sql(self):
        verify(self.root)

    def test_reject_changed_results(self):
        for q, before, after in [
            (1, "delivered=316981", "delivered=316982"),
            (2, "position=1, city=Bengaluru", "position=1, city=Mumbai"),
            (6, "cm_per_order=-21.522", "cm_per_order=21.522"),
            (12, "free_delivery=0.746706, control=0.650129",
                 "free_delivery=0.650129, control=0.746706"),
        ]:
            with self.subTest(question=q):
                self.change("Tables.md", before, after)
                with self.assertRaisesRegex(ValueError, f"Q{q} answer"):
                    verify(self.root)

    def test_whitespace_allowed_but_wrong_join_rejected(self):
        self.change("answers.sql", "LEFT JOIN", "LEFT\n    JOIN")
        verify(self.root)
        self.change("answers.sql", "LEFT JOIN", "INNER JOIN")
        with self.assertRaisesRegex(ValueError, "Q12 Tables.md SQL"):
            verify(self.root)
        self.change("Tables.md", "LEFT JOIN", "INNER JOIN")
        with self.assertRaisesRegex(ValueError, "Q12 PDF SQL"):
            verify(self.root)

    def test_wrong_single_page_memo_rejected(self):
        from pypdf import PdfReader, PdfWriter

        wrong = PdfWriter()
        wrong.add_page(PdfReader(self.root / REPORT).pages[1])
        wrong.write(self.root / MEMO)
        with self.assertRaisesRegex(ValueError, "CFO memo text differs"):
            verify(self.root)
