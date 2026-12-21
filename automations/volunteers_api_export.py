#!/usr/bin/env python3
"""
volunteers_api_export.py

Fetches the all-Regions officer list of every student OU (Student Branch,
Section Student Branch, Student Branch Chapter, Affinity; vacant seats
included) from OU Analytics through the Tableau REST API, signed in with a
personal access token, and writes it as vTools's tab-delimited UTF-16
`Volunteer List by OU.csv`, so every loader reads it unchanged.

    OU_ANALYTICS_PAT_NAME=... OU_ANALYTICS_PAT=... \\
        automations/.venv/bin/python automations/volunteers_api_export.py \\
        --out "global/data/Volunteer List by OU.csv"

The view is "Queries for Tableau API users" > Volunteer Positions & History >
Volunteer Positions (the copy in "IEEE OU Analytics" returns no rows through
the API). Its CSV header names carry stray spaces ("Volunteer Position Status ",
"Email Address  "), and the loaders look columns up by exact name: an unstripped
status column reads as empty, which load_officers() treats as a current
officer. So every name is stripped here, and the run stops before writing
anything if a column the loaders need is missing.
"""

import argparse
import csv
import io
import os
import sys
from pathlib import Path

SERVER = "https://tblanalytics.ieee.org"
SITE = "IEEE"
VIEW_ID = "53aef8cf-e84c-445d-9368-4ff94acbc777"
OU_TYPES = "Student Branch,Section Student Branch,Student Branch Chapter,Affinity"
# Read by load_officers(), scope_volunteers.py, chapter_outreach/,
# officer_terms/, officer_lookup/ and r9/generate_section_sheet.py.
REQUIRED_COLUMNS = (
    "OU Type", "OU Name", "OU SPO ID", "OU Position", "OU Position Status",
    "Volunteer Position Status", "Member/Customer Number", "First Name",
    "Last Name", "Email Address", "OK to Contact", "Position Start", "Position End",
)


def clean(text: str) -> tuple[list[str], list[list[str]]]:
    """(header with every name stripped, data rows) of the API's CSV text.
    Exits if a required column is missing or there are no data rows."""
    rows = list(csv.reader(io.StringIO(text)))
    header = [name.strip() for name in rows[0]] if rows else []
    missing = [c for c in REQUIRED_COLUMNS if c not in header]
    if missing:
        sys.exit(f"The API's volunteer CSV lacks {', '.join(missing)}; not writing it.")
    if len(rows) < 2:
        sys.exit("The API returned no volunteer rows; not writing the file.")
    return header, rows[1:]


def write(header: list[str], rows: list[list[str]], out: Path) -> None:
    """vTools's format, through a .tmp so a failed write keeps the old file."""
    tmp = out.with_name(out.name + ".tmp")
    with open(tmp, "w", encoding="utf-16", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)
    tmp.replace(out)


def fetch() -> str:
    import tableauserverclient as TSC  # only the fetch needs it, not the tests

    name, secret = os.environ.get("OU_ANALYTICS_PAT_NAME"), os.environ.get("OU_ANALYTICS_PAT")
    if not (name and secret):
        sys.exit("Set OU_ANALYTICS_PAT_NAME and OU_ANALYTICS_PAT (e.g. in .envrc); see automations/README.md.")
    server = TSC.Server(SERVER, use_server_version=True)
    with server.auth.sign_in(TSC.PersonalAccessTokenAuth(name, secret, site_id=SITE)):
        view = server.views.get_by_id(VIEW_ID)
        options = TSC.CSVRequestOptions()
        options.vf("OU Type", OU_TYPES)
        server.views.populate_csv(view, options)
        return b"".join(view.csv).decode("utf-8-sig")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[1])
    ap.add_argument("--out", type=Path, required=True, help="Output path, e.g. global/data/Volunteer List by OU.csv")
    args = ap.parse_args()
    header, rows = clean(fetch())
    write(header, rows, args.out)
    print(f"Saved {args.out} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
