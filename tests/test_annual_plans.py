"""Annual Plans, the Rebates tab they feed, and the year close.
Synthetic data only, no network.

Run from the repo root: python3 -m unittest discover tests
"""
import csv
import io
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "automations"))

import annual_plans_export as ape  # noqa: E402
import close_year  # noqa: E402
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


class RebatesTest(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.tmp = Path(d.name)
        self.units = {
            "STB1": gvr.OU("One", "STB1", "Student Branch", "U1", 30),
            "STB2": gvr.OU("Two", "STB2", "Student Branch", "U2", 20),
            "SBC1": gvr.OU("Ch", "SBC1", "Student Branch Chapter", "U1", 5),
        }
        for ou in self.units.values():
            ou.officers = {"Chair", "Counselor"}
            ou.events_by_year = {2026: [4, 1], 2027: [9, 0]}
        self.load_plans(2027)
        year = mock.patch.object(gvr, "VITALITY_YEAR", 2027)  # the rebate its pages show
        year.start()
        self.addCleanup(year.stop)

    def load_plans(self, year):
        ape.write(ape.reduce_plans(download(("STB1", str(year), CHAIR)), year), self.tmp / "plans.csv")
        gvr.load_annual_plans(self.units, self.tmp / "plans.csv")

    def update(self, *day):
        return gvr.update_rebates(list(self.units.values()), self.tmp, date(*day))

    def test_open_rebate_year(self):
        for day, year in (((2026, 10, 31), None), ((2026, 11, 1), 2027), ((2027, 3, 15), 2027), ((2027, 3, 16), None),
                          ((2027, 11, 1), 2028)):
            self.assertEqual(gvr.open_rebate_year(date(*day)), year)

    def test_events_download_reaches_the_year_the_open_rebate_needs(self):
        with mock.patch.object(gvr, "VITALITY_YEAR", 2027):
            self.assertEqual([gvr.events_start_year(date(2027, m, 1)) for m in (1, 6, 11)], [2026, 2027, 2027])

    def test_each_requirement_is_needed_but_only_members_make_it_eligible(self):
        ok = (12, 4, True, True, "Submitted, not signed")
        self.assertTrue(gvr.evaluate_rebate(*ok)["complete"])
        for i, bad in enumerate((11, 3, False, False, "Not submitted")):
            result = gvr.evaluate_rebate(*ok[:i], bad, *ok[i + 1:])
            self.assertEqual((result["requirements_met"], result["complete"], result["eligible"]), (3, False, i != 0))

    def test_december_members_january_events_then_frozen(self):
        rows = self.update(2026, 12, 31)[2027]
        self.assertEqual(set(rows), {"STB1", "STB2"})  # branches only
        self.assertEqual((rows["STB1"]["Events"], rows["STB1"]["Requirements Met"], rows["STB2"]["Requirements Met"]), ("4", "4/4", "3/4"))
        self.assertEqual({row["Eligible"] for row in rows.values()}, {"Yes"})  # both had 12 members
        one = self.units["STB1"]
        one.member_count, one.events_by_year = 2, {2026: [5, 0]}  # a late report arrives
        row = self.update(2027, 1, 20)[2027]["STB1"]
        self.assertEqual((row["Members"], row["Events"], row["Eligible"]), ("30", "5", "Yes"))
        one.officers = set()
        self.assertEqual(self.update(2027, 3, 16)[2027]["STB1"], row)

    def test_failed_plans_fetch_still_saves_december_members(self):
        self.update(2026, 12, 30)
        for ou in self.units.values():
            ou.annual_plan = ou.annual_plan_year = ""
        self.units["STB1"].member_count = 13
        saved = self.update(2026, 12, 31)
        row = saved[2027]["STB1"]
        self.assertEqual((row["Members"], row["Annual Plan"][:9], row["Eligible"]), ("13", "Submitted", "Yes"))
        self.assertEqual(self.update(2027, 1, 2), saved)  # from January the file stays as it was

    def test_branch_missing_from_a_january_run_keeps_december_members(self):
        self.update(2026, 12, 31)
        one = self.units.pop("STB1")
        self.assertEqual(self.update(2027, 1, 10)[2027]["STB1"]["Members"], "30")
        one.member_count = 9
        self.units["STB1"] = one
        self.assertEqual(self.update(2027, 1, 11)[2027]["STB1"]["Members"], "30")

    def test_branches_created_from_january_do_not_apply(self):
        self.update(2026, 12, 31)
        self.units["STB3"] = gvr.OU("New", "STB3", "Student Branch", "U3", 40)
        self.assertEqual(set(self.update(2027, 1, 1)[2027]), {"STB1", "STB2"})

    def test_without_a_december_file_nothing_is_guessed(self):
        self.assertEqual(self.update(2027, 1, 1), {})
        self.assertFalse((self.tmp / "rebates_2027.csv").exists())

    def test_next_rebate_is_saved_but_shown_only_in_its_own_year(self):
        with mock.patch.object(gvr, "VITALITY_YEAR", 2026):
            self.assertEqual(self.update(2026, 12, 31), {})
        self.assertTrue((self.tmp / "rebates_2027.csv").exists())
        self.assertEqual(set(self.update(2027, 1, 2)), {2027})

    def test_quick_wins_list_branches_missing_one(self):
        # STB1 is complete, STB2 only lacks the plan, STB4 only lacks members so it isn't eligible
        self.units["STB4"] = gvr.OU("Four", "STB4", "Student Branch", "U4", 11)
        self.units["STB4"].officers = {"Chair", "Counselor"}
        self.units["STB4"].events_by_year, self.units["STB4"].annual_plan = {2026: [4, 0]}, "Submitted, not signed"
        rebates = self.update(2026, 12, 31)
        self.assertEqual((rebates[2027]["STB4"]["Requirements Met"], rebates[2027]["STB4"]["Eligible"]), ("3/4", "No"))
        t = self.tmp
        gvr.build_dashboard(list(self.units.values()), t / "d.html", t / "e", t / "h", t / "s", t / "g", t / "p", rebates=rebates)
        panel = (t / "d.html").read_text(encoding="utf-8").split('id="tab-rebate-wins-2027"')[1].split('id="tab-by-group"')[0]
        self.assertIn('data-spoid="stb2"', panel)
        self.assertNotIn('data-spoid="stb1"', panel)
        self.assertNotIn('data-spoid="stb4"', panel)
        self.assertIn("Submit the 2027 Annual Plan", panel)

    def test_tab(self):
        t = self.tmp
        for rebates in (self.update(2026, 12, 31), {}):
            gvr.build_dashboard(list(self.units.values()), t / "d.html", t / "e", t / "h", t / "s", t / "g", t / "p", rebates=rebates)
            page = (t / "d.html").read_text(encoding="utf-8")
            self.assertEqual("showTab('rebates-2027')" in page, bool(rebates))
            self.assertEqual("Submitted, signed by Chair" in page, bool(rebates))
            self.assertEqual('id="rebate-popup"' in page, bool(rebates))
            self.assertNotIn("rebates-2028", page)

    def test_rebate_status_wording(self):
        self.units["STB2"].events_by_year = {2026: [1, 0]}
        self.units["STB4"] = gvr.OU("Four", "STB4", "Student Branch", "U4", 11)
        rebates = self.update(2026, 12, 31)
        t = self.tmp
        gvr.build_dashboard(list(self.units.values()), t / "d.html", t / "e", t / "h", t / "s", t / "g", t / "p", rebates=rebates)
        panel = (t / "d.html").read_text(encoding="utf-8").split('id="tab-rebates-2027"')[1].split('id="tab-rebate-wins-2027"')[0]
        for text in ("2026 Members", "Requirements complete · 4/4", "Eligible · 2/4",
                     "Needs 3 more events held in 2026, 2027 Annual Plan", "Not eligible · 11 of 12 members"):
            self.assertIn(text, panel)
        self.assertEqual([panel.count(f'data-rebate="{s}"') for s in ("complete", "missing", "ineligible")], [1, 1, 1])

    def test_tab_uses_the_stored_members_and_officers(self):
        rebates = self.update(2026, 12, 31)
        self.units["STB1"].member_count = 2
        rebates[2027]["STB2"].update(Counselor="No")
        t = self.tmp
        gvr.build_dashboard(list(self.units.values()), t / "d.html", t / "e", t / "h", t / "s", t / "g", t / "p", rebates=rebates)
        panel = (t / "d.html").read_text(encoding="utf-8").split('id="tab-rebates-2027"')[1].split('id="tab-rebate-wins-2027"')[0]
        self.assertIn('data-members="30"', panel)
        self.assertIn("Partial ▸", panel)
        self.assertEqual(panel.count('class="chip"'), 12)  # six roles for each of the two branches


class CloseYearTest(unittest.TestCase):
    def test_archives_once_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            for source in close_year.PAGES:
                path = base / source if "." in source else base / source / "index.html"
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(source)
            for folder in close_year.RAW_DIRS:
                (base / folder).mkdir(parents=True, exist_ok=True)
                (base / folder / "raw.csv").write_text("x")
            close_year.close_year(base, 2026)
            self.assertEqual((base / "2026/index.html").read_text(), "vitality_dashboard.html")
            self.assertEqual((base / "2026/beta_r9/index.html").read_text(), "r9/dashboards")
            self.assertTrue((base / "archive/2026-close/r9/R9 Data/raw.csv").exists())
            self.assertFalse((base / "2026/raw.csv").exists())  # personal data stays out of the published copy
            (base / "vitality_dashboard.html").write_text("changed")
            with self.assertRaises(SystemExit):
                close_year.close_year(base, 2026)
            self.assertEqual((base / "2026/index.html").read_text(), "vitality_dashboard.html")

    def test_past_years_links_work_from_inside_the_archive(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            (base / "2026").mkdir()
            for source, prefix, page in (("vitality_dashboard.html", "", "index.html"),
                                         ("r9/dashboards/index.html", "../", "beta_r9/index.html"),
                                         ("global/dashboards/index.html", "../", "beta_global/index.html")):
                (base / source).parent.mkdir(parents=True, exist_ok=True)
                with mock.patch.object(gvr, "BASE_DIR", base):
                    (base / source).write_text(gvr.past_years_html(prefix, page) + '\n<a href="x.csv">x</a>')
            for source in ("vitality_report.csv", "university_report.html", "society_report.html"):
                (base / source).write_text("")
            close_year.close_year(base, 2027)
            for page in ("index.html", "beta_r9/index.html", "beta_global/index.html"):
                archived = base / "2027" / page
                text = archived.read_text()
                href = text.split('href="')[1].split('"')[0]
                self.assertEqual((archived.parent / href).resolve(), (base / "2026" / page).resolve())
                self.assertIn('href="x.csv"', text)

    def test_missing_page_archives_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(SystemExit):
                close_year.close_year(Path(d), 2026)
            self.assertEqual(list(Path(d).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
