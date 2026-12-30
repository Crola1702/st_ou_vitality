#!/usr/bin/env python3
"""
annual_plans_export.py

Fetches which Student Branches submitted their Annual Plan, for every Region,
from vTools Student Branch Reporting (sbr.vtools.ieee.org > Submitted Plans):

    IEEE_EMAIL=... IEEE_PASSWORD=... \\
        automations/.venv/bin/python automations/annual_plans_export.py \\
        --out "global/data/Annual Plans.csv"

The page's Download button is a plain GET of search.csv behind IEEE SSO, so
this signs in through the shared sso_login (a browser window) and requests it
with that session. The download also holds officer names, emails and branch
finances: only COLUMNS below are ever written to disk.
"""

import argparse
import csv
import io
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from generate_vitality_report import open_rebate_year  # noqa: E402

URL = "https://sbr.vtools.ieee.org/tego_/plans/search"
SOURCE_COLUMNS = ("School Code", "Reporting Year", "Status", "Last Updated", "Signatures")
COLUMNS = ("SPO ID", "Reporting Year", "Status", "Last Updated", "Signed By")


def reduce_plans(text: str, year: int) -> list[dict]:
    """The rows to keep, without names. Exits if the download isn't the
    expected CSV (e.g. a login page) or has no plan for `year`."""
    reader = csv.DictReader(io.StringIO(text, newline=""))
    missing = [c for c in SOURCE_COLUMNS if c not in (reader.fieldnames or [])]
    if missing:
        sys.exit(f"The annual plans download lacks {', '.join(missing)}; not writing it.")
    rows = []
    for row in reader:
        if row["Reporting Year"].strip() != str(year):
            continue
        # "Electronically signed by Branch Chair, <name> on <date>, Electronically signed by ..."
        # (the web page writes "branch" in lowercase)
        signatures = row["Signatures"].strip()
        signers = set(re.findall(r"signed by [Bb]ranch (Chair|Counselor)\b", signatures))
        if signatures and not signers:
            sys.exit("The signature wording changed; not writing plans that would read as unsigned.")
        rows.append({
            "SPO ID": row["School Code"].strip(),
            "Reporting Year": year,
            "Status": row["Status"].strip(),
            "Last Updated": row["Last Updated"].strip(),
            "Signed By": " and ".join(sorted(signers)),
        })
    if not rows:
        sys.exit(f"No annual plans for {year} in the download; not writing the file.")
    return rows


def fetch(year: int) -> str:
    from playwright.sync_api import sync_playwright

    from sso_login import sso_login

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        sso_login(context.new_page(), URL, "sbr.vtools.ieee.org")
        # A blank region and section mean every branch worldwide.
        response = context.request.get(URL + ".csv", params={
            "_sub": "true", "school": "", "region": "", "section": "", "year": str(year), "commit": "Search",
        })
        if not response.ok:
            sys.exit(f"The annual plans download failed with HTTP {response.status}.")
        text = response.text()
        browser.close()
    return text


def write(rows: list[dict], out: Path) -> None:
    """Through a .tmp so a failed write keeps the old file."""
    tmp = out.with_name(out.name + ".tmp")
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    tmp.replace(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True, help="Output CSV path")
    ap.add_argument("--year", type=int, default=open_rebate_year(date.today()),
                    help="Reporting year (default: the rebate year still open, 1 November to 15 March)")
    args = ap.parse_args()
    if args.year is None:
        print("No rebate is open today, so no annual plans to fetch.")
        sys.exit(0)
    plans = reduce_plans(fetch(args.year), args.year)
    write(plans, args.out)
    print(f"Saved {len(plans)} annual plans for {args.year} to {args.out}")
