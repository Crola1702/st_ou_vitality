"""automations/volunteers_api_export.py: cleaning the API's volunteer CSV.
Synthetic data only, no network.

Run from the repo root: python3 -m unittest discover tests
"""
import csv
import io
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "automations"))

import volunteers_api_export as vae  # noqa: E402
from generate_vitality_report import OU, load_officers, read_vtools_tsv  # noqa: E402

# Header names padded the way the API sends them.
API_HEADER = [n + " " if i % 2 else " " + n for i, n in enumerate(vae.REQUIRED_COLUMNS)]


def api_csv(*rows: dict) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(API_HEADER)
    for row in rows:
        writer.writerow([row.get(name, "") for name in vae.REQUIRED_COLUMNS])
    return buf.getvalue()


def officer(position, status="Active", seat="Filled"):
    return {"OU SPO ID": "STB00001", "OU Position": position,
            "OU Position Status": seat, "Volunteer Position Status": status}


class CleanTest(unittest.TestCase):
    def test_strips_every_header_name(self):
        header, rows = vae.clean(api_csv(officer("Chair")))
        self.assertEqual(header, list(vae.REQUIRED_COLUMNS))
        self.assertEqual(len(rows), 1)

    def test_missing_required_column_stops(self):
        text = api_csv(officer("Chair")).replace("Volunteer Position Status", "Status", 1)
        with self.assertRaises(SystemExit):
            vae.clean(text)

    def test_header_only_or_empty_stops(self):
        for text in (api_csv(), ""):
            with self.assertRaises(SystemExit):
                vae.clean(text)


class WriteTest(unittest.TestCase):
    def test_past_and_vacant_seats_do_not_count_as_officers(self):
        text = api_csv(officer("Chair"), officer("Counselor", status="Past"),
                       officer("Treasurer", seat="Vacant"))
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "Volunteer List by OU.csv"
            vae.write(*vae.clean(text), out)
            self.assertEqual(next(read_vtools_tsv(out))["Volunteer Position Status"], "Active")
            ou = OU(name="B", spoid="STB00001", ou_type="Student Branch", university="U", member_count=0)
            load_officers({"STB00001": ou}, out)
        self.assertEqual(ou.officers, {"Chair"})


if __name__ == "__main__":
    unittest.main()
