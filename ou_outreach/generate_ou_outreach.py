#!/usr/bin/env python3
"""Prepare a revitalization-outreach list for every student OU (Student
Branches, Chapters and Affinity Groups) that doesn't meet all 3 vitality
requirements (members, events, officers).

For every such OU, collects:
  - every officer registered for it in vTools (Chair, Counselor/Advisor,
    Vice Chair, Secretary, Treasurer, Webmaster), skipping anyone marked
    "OK to Contact" = N
  - for Chapters and Affinity Groups, also the Chair and Counselor of the
    parent Student Branch, matched by exact School Name between the two
    member-count exports (SPOID numbering isn't consistent enough between
    STB/SBC to join on)

and writes `ou_outreach.csv`, meant to be imported into a Google Sheet
and consumed by the Apps Script that sends the revitalization email to
each OU's recipient list (handed off, no longer kept in this repo).

This file contains personal data (names, emails) and MUST stay
git-ignored (see .gitignore).
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

THIS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(THIS_DIR.parent))

from generate_vitality_report import (
    CRITERIA,
    OU,
    VOLUNTEER_FILE,
    counselor_role,
    evaluate,
    load_events,
    load_officers,
    load_ou_universe,
    normalize_position,
    read_vtools_tsv,
)

OUTPUT_PATH = THIS_DIR / "ou_outreach.csv"

OFFICER_POSITIONS = ["Chair", "Counselor", "Advisor", "Vice Chair", "Secretary", "Treasurer", "Webmaster"]
OU_TYPE_ORDER = ["Student Branch", "Student Branch Chapter", "Affinity Group"]


def load_contacts() -> dict[str, list[dict]]:
    """spoid -> list of {position, name, email} for OK-to-contact officers."""
    contacts: dict[str, list[dict]] = {}
    for row in read_vtools_tsv(VOLUNTEER_FILE):
        if row.get("OK to Contact", "").strip() != "Y":
            continue
        email = row.get("Email Address", "").strip()
        position = normalize_position(row["OU Position"].strip())
        if not email or position not in OFFICER_POSITIONS:
            continue
        spoid = row["OU SPO ID"].strip()
        name = f"{row.get('First Name', '').strip()} {row.get('Last Name', '').strip()}".strip()
        contacts.setdefault(spoid, []).append({"position": position, "name": name, "email": email})
    return contacts


def format_contacts(contacts: list[dict]) -> str:
    return "; ".join(f"{c['name']} <{c['email']}>" for c in contacts)


def missing_requirements(ou: OU, result: dict) -> str:
    criteria = CRITERIA[ou.ou_type]
    bits = []
    if not result["members_met"]:
        bits.append(f"Miembros: {ou.member_count}/{criteria['min_members']} requeridos")
    if not result["events_met"]:
        label = "Eventos técnicos reportados" if criteria["technical_only"] else "Eventos reportados"
        bits.append(f"{label}: {result['event_count']}/{criteria['min_events']} requeridos")
    if not result["chair_met"]:
        bits.append("Chair no reportado en vTools")
    if not result["counselor_met"]:
        bits.append(f"{result['role2']} no reportado en vTools")
    return "; ".join(bits)


def build_rows(units: list[OU], contacts_by_spoid: dict[str, list[dict]]) -> list[dict]:
    branches_by_university = {ou.university: ou for ou in units if ou.ou_type == "Student Branch"}
    branch_leaders = ("Chair", counselor_role("Student Branch"))

    rows = []
    for ou in units:
        result = evaluate(ou)
        if result["overall"]:
            continue  # fully compliant, no outreach needed
        criteria = CRITERIA[ou.ou_type]

        own_contacts = contacts_by_spoid.get(ou.spoid, [])
        branch = None if ou.ou_type == "Student Branch" else branches_by_university.get(ou.university)
        branch_contacts = [
            c for c in contacts_by_spoid.get(branch.spoid, []) if c["position"] in branch_leaders
        ] if branch else []
        emails: dict[str, str] = {}
        for c in own_contacts + branch_contacts:
            emails.setdefault(c["email"].lower(), c["email"])
        recipients = list(emails.values())

        rows.append(
            {
                "OU Name": ou.name,
                "OU Type": ou.ou_type,
                "OU SPO ID": ou.spoid,
                "University": ou.university,
                "Society": ou.society,
                "Requirements Met": f"{result['requirements_met']}/3",
                "Members": f"{ou.member_count}/{criteria['min_members']} {'OK' if result['members_met'] else 'MISSING'}",
                "Events": f"{result['event_count']}/{criteria['min_events']} {'OK' if result['events_met'] else 'MISSING'}",
                "Officers Status": result["officers_status"],
                "Missing Requirements": missing_requirements(ou, result),
                "Officer Contacts": format_contacts(own_contacts),
                "Parent Student Branch": branch.name if branch else "",
                "Parent STB SPO ID": branch.spoid if branch else "",
                "STB Chair/Counselor Contacts": format_contacts(branch_contacts),
                "All Recipient Emails": "; ".join(recipients),
                "Recipient Count": len(recipients),
            }
        )

    rows.sort(key=lambda r: (OU_TYPE_ORDER.index(r["OU Type"]), r["OU Name"]))
    return rows


def main() -> None:
    units_map = load_ou_universe()
    load_officers(units_map)
    load_events(units_map)
    rows = build_rows(list(units_map.values()), load_contacts())

    fieldnames = list(rows[0].keys()) if rows else []
    with open(OUTPUT_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    no_recipients = sum(1 for r in rows if r["Recipient Count"] == 0)
    print(f"Wrote {OUTPUT_PATH.name}: {len(rows)} non-compliant OUs ({no_recipients} with zero contactable recipients).")


if __name__ == "__main__":
    main()
