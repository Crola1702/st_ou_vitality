import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from generate_vitality_report import OU
from ou_outreach.generate_ou_outreach import build_rows


def contact(position, email):
    return {"position": position, "name": position, "email": email}


class BuildRowsTest(unittest.TestCase):
    def test_every_ou_type_with_its_own_thresholds_and_contacts(self):
        school = "Universidad X"
        branch = OU(school, "STB1", "Student Branch", school, 10)
        chapter = OU("Universidad X,PE31", "SBC1", "Student Branch Chapter", school, 6)
        chapter.events_general = 5  # non-technical: doesn't count for a Chapter
        group = OU("Universidad X,WIE", "SBA1", "Affinity Group", school, 6)
        group.events_general = 2
        healthy = OU("Universidad X,RA24", "SBC2", "Student Branch Chapter", school, 6)
        healthy.events_technical = 2
        healthy.officers = {"Chair", "Advisor"}
        rows = build_rows([group, chapter, branch, healthy], {
            "STB1": [contact("Chair", "chair@x.org"), contact("Secretary", "sec@x.org")],
            "SBC1": [contact("Chair", "CHAIR@x.org"), contact("Advisor", "adv@x.org")],
        })
        got = {r["OU SPO ID"]: r for r in rows}
        self.assertEqual(list(got), ["STB1", "SBC1", "SBA1"])
        self.assertEqual((got["STB1"]["Members"], got["STB1"]["Events"]), ("10/12 MISSING", "0/4 MISSING"))
        self.assertEqual(got["STB1"]["Parent Student Branch"], "")
        self.assertIn("Counselor no reportado", got["STB1"]["Missing Requirements"])
        self.assertIn("Eventos técnicos reportados: 0/2", got["SBC1"]["Missing Requirements"])
        self.assertEqual(got["SBC1"]["All Recipient Emails"], "CHAIR@x.org; adv@x.org")
        self.assertEqual(got["SBA1"]["Events"], "2/2 OK")
        self.assertEqual(got["SBA1"]["All Recipient Emails"], "chair@x.org")


if __name__ == "__main__":
    unittest.main()
