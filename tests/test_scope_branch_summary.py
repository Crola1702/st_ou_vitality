"""automations/scope_branch_summary.py: cutting the unfiltered Student Branch
Summary exports to one Section/Region by name. Synthetic data only.

Run from the repo root: python3 -m unittest discover tests
"""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "automations"))

import scope_branch_summary as sbs  # noqa: E402

HEADER = "Student Branch SPO ID\tSection Name   \tRegion Name     \n"


class ScopeBranchSummaryTest(unittest.TestCase):
    def test_matches_header_and_value_ignoring_trailing_spaces(self):
        rows = [
            {"Section Name   ": "Colombia Section", "x": "1"},
            {"Section Name   ": "Colombian Caribbean Section", "x": "2"},
            {"Section Name   ": "Colombia Section ", "x": "3"},
        ]
        kept = list(sbs.scope_rows(rows, "Section Name", "Colombia Section"))
        self.assertEqual([r["x"] for r in kept], ["1", "3"])

    def test_writes_both_files_in_vtools_format(self):
        with tempfile.TemporaryDirectory() as d:
            src, dst = Path(d) / "src", Path(d) / "dst"
            src.mkdir(); dst.mkdir()
            for name in sbs.FILES:
                (src / name).write_text(
                    HEADER + "STB1\tColombia Section\tLatin America - Region 9\n"
                    "STB2\tAlgeria Section\tEurope, Middle East, Africa - Region 8\n",
                    encoding="utf-16")
            sbs.main(src, "Region Name", "Latin America - Region 9", dst)
            for name in sbs.FILES:
                text = (dst / name).read_text(encoding="utf-16")
                self.assertEqual(text, HEADER + "STB1\tColombia Section\tLatin America - Region 9\n")

    def test_empty_cut_leaves_destination_untouched(self):
        with tempfile.TemporaryDirectory() as d:
            src, dst = Path(d) / "src.csv", Path(d) / "dst.csv"
            src.write_text(HEADER + "STB2\tAlgeria Section\tR8\n", encoding="utf-16")
            dst.write_text("previous", encoding="utf-8")
            with self.assertRaises(SystemExit):
                sbs.scope_file(src, dst, "Section Name", "Colombia Section")
            self.assertEqual(dst.read_text(encoding="utf-8"), "previous")


if __name__ == "__main__":
    unittest.main()
