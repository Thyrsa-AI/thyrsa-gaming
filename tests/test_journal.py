import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "journal"))
from thyrsa_journal import db as J


class JournalTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); self.c = J.connect(os.path.join(self.d, "j.db"))

    def test_add_search_update(self):
        i = J.add(self.c, "issues", title="dressing invisible in player build", area="rendering", rejected="wrong bounds; wrong positions")
        J.add(self.c, "lessons", title="instancing variant stripped", body="keep one material asset with GPU instancing in the build")
        self.assertTrue(any(r["tbl"] == "lessons" for r in J.search(self.c, "instancing")))
        self.assertTrue(any(r["rid"] == i for r in J.search(self.c, "bounds")))
        J.update(self.c, "issues", i, status="fixed", fix="keeper material")
        self.assertEqual(J.rows(self.c, "issues", "status=?", ("fixed",))[0]["fix"], "keeper material")

    def test_no_unknown_columns_or_tables(self):
        with self.assertRaises(ValueError): J.add(self.c, "issues", nope="x")
        with self.assertRaises(ValueError): J.add(self.c, "users; drop table issues", title="x")

    def test_scores(self):
        J.add(self.c, "scores", piece="sky", axis="dusk", score=8, basis="seen")
        J.add(self.c, "scores", piece="sky", axis="noon", score=9, basis="reported")
        J.add(self.c, "scores", piece="sky", axis="dusk", score=9.5, basis="seen")
        a = J.average(self.c, "sky")
        self.assertEqual(a["average"], 9.25); self.assertFalse(a["all_seen"])

    def test_evidence_verdict_checked(self):
        import sqlite3
        with self.assertRaises(sqlite3.IntegrityError): J.add(self.c, "evidence", build="1", verdict="probably")


if __name__ == "__main__":
    unittest.main()
