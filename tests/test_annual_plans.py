"""Annual Plan column: reducing the SBR download, the loader, and the dashboard.
Synthetic data only, no network.

Run from the repo root: python3 -m unittest discover tests
"""
import csv
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "automations"))

import annual_plans_export as ape  # noqa: E402
import generate_vitality_report as gvr  # noqa: E402

CHAIR = "Electronically signed by Branch Chair, Ana Counselor on 25 Nov 2026 10:00 AM"
COUNSELOR = "Electronically signed by Branch Counselor, Luis Demo on 26 Nov 2026 11:00 AM"


def download(*rows) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Plan Id", *ape.SOURCE_COLUMNS, "Student Branch Chair Email"])
    for code, year, signatures in rows:
        writer.writerow(["1", code, year, "Submitted", "25 Nov 2026 10:00 AM", signatures, "ana@example.com"])
    return buf.getvalue()


class ReducePlansTest(unittest.TestCase):
    def test_keeps_signer_roles_and_no_personal_data(self):
        rows = ape.reduce_plans(download(
            ("STB1", "2027", CHAIR), ("STB2", "2027", f"{CHAIR}, {COUNSELOR}"), ("STB3", "2027", ""), ("STB4", "2026", CHAIR),
        ), 2027)
        self.assertEqual([(r["SPO ID"], r["Signed By"]) for r in rows],
                         [("STB1", "Chair"), ("STB2", "Chair and Counselor"), ("STB3", "")])
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "plans.csv"
            ape.write(rows, out)
            text = out.read_text(encoding="utf-8")
        for personal in ("Ana", "Luis", "@"):
            self.assertNotIn(personal, text)

    def test_stops_on_a_login_page_no_plans_or_new_signature_wording(self):
        for text in (download(("STB1", "2027", "Firmado por X")), "<!DOCTYPE html>\n<html></html>", download(("STB1", "2026", ""))):
            with self.assertRaises(SystemExit):
                ape.reduce_plans(text, 2027)


class DashboardColumnTest(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.tmp = Path(d.name)
        self.units = {
            "STB1": gvr.OU("One", "STB1", "Student Branch", "U1", 30),
            "STB2": gvr.OU("Two", "STB2", "Student Branch", "U2", 20),
            "SBC1": gvr.OU("Ch", "SBC1", "Student Branch Chapter", "U1", 5),
        }

    def page(self) -> str:
        t = self.tmp
        gvr.build_dashboard(list(self.units.values()), t / "d.html", t / "e", t / "h", t / "s", t / "g", t / "p")
        return (t / "d.html").read_text(encoding="utf-8")

    def test_column_from_the_file(self):
        before = {k: gvr.evaluate(ou) for k, ou in self.units.items()}
        ape.write(ape.reduce_plans(download(("STB1", "2027", CHAIR)), 2027), self.tmp / "plans.csv")
        gvr.load_annual_plans(self.units, self.tmp / "plans.csv")
        self.assertEqual([ou.annual_plan for ou in self.units.values()],
                         ["Submitted, signed by Chair", "Not submitted", ""])
        self.assertEqual(before, {k: gvr.evaluate(ou) for k, ou in self.units.items()})  # informational only
        page = self.page()
        self.assertIn('id="plan-toggle"', page)
        self.assertEqual(page.count('<th class="plan-col">Annual Plan 2027</th>'), 1)  # branches only
        self.assertEqual(page.count('<td class="plan-col">'), 2)
        data = json.loads(page.split('<script id="export-data" type="application/json">', 1)[1].split("</script>", 1)[0])
        self.assertEqual({r["id"]: r.get("pl") for r in data["ous"]},
                         {"STB1": "Submitted, signed by Chair", "STB2": "Not submitted", "SBC1": None})
        gvr.write_csv(list(self.units.values()), self.tmp / "r.csv")
        with open(self.tmp / "r.csv", encoding="utf-8") as f:
            self.assertEqual([(r["Annual Plan Year"], r["Annual Plan"]) for r in csv.DictReader(f)][1:],
                             [("2027", "Not submitted"), ("", "")])

    def test_no_file_no_column(self):
        gvr.load_annual_plans(self.units, self.tmp / "missing.csv")
        self.assertEqual({ou.annual_plan for ou in self.units.values()}, {""})
        page = self.page()
        self.assertNotIn('id="plan-toggle"', page)
        self.assertNotIn('class="plan-col"', page)


if __name__ == "__main__":
    unittest.main()
