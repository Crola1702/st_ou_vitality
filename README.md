# IEEE Student OU Vitality Dashboard

Calculate the vitality of IEEE Student Organizational Units (Student Branches,
Student Branch Chapters, and Affinity Groups) from vTools exports, and
publish the result as a CSV report and a color-coded HTML dashboard.

A live copy of the generated dashboard (built from whatever data was last
committed) is published via GitHub Pages — see the repo's **About** section
for the link.

## How it works

`generate_vitality_report.py` reads four vTools CSV exports and evaluates
each OU against IEEE's minimum activity requirements:

| OU Type | Min Members | Event requirement | Required officers |
|---|---|---|---|
| Student Branch | 12 | ≥4 events (any category) | Chair, Counselor |
| Student Branch Chapter | 6 | ≥2 **Technical** events | Chair, Advisor |
| Affinity Group | 6 | ≥2 events (any category) | Chair, Advisor |

Vice Chair, Secretary, Treasurer and Webmaster are tracked as optional
officer roles (shown in yellow when missing, rather than red).

Only **reported** events (a post-event report submitted in vTools) count
toward the Events requirement, held in `VITALITY_YEAR` (2026),
excluding cancelled events. Events that are scheduled/hosted but not yet
reported are tallied separately and shown as an informational "+N
unreported" note — they don't count until reported.

Officer titles are normalized before matching (vTools sometimes prefixes
them, e.g. "Affinity Group Chair" or "SIGHT Advisor", instead of using the
plain role name — see `normalize_position()`), so those still count as
Chair/Advisor/etc.

The dashboard has a **Quick Wins** tab: units missing exactly one of the
3 requirements (Members, Events, or Officers), sorted by smallest gap
first — the fastest path to full compliance for each of them.

Every run also appends a snapshot to `vitality_history.csv` (one row per
OU: date, requirements met, members/events/officers status — no personal
data, safe to commit) so trends build up over time as you re-run the
script. Re-running on the same day replaces that day's snapshot (it won't
duplicate it), so a later re-export corrects an earlier run.

The dashboard's **Trends** tab charts % of OUs meeting full vitality over
time, one line per OU type, built from `vitality_history.csv`. With a
single snapshot recorded it just shows a dot per type; the lines fill in
as more monthly runs accumulate.

If `Member Detail View.csv` (see below) is present, every run also appends
a snapshot to `society_membership_history.csv` — one row per IEEE Society:
date, society, member count (Colombia Section only). This is aggregate
data only — no membership numbers, no names — safe to commit and publish,
unlike the source file. The Trends tab charts member count over time
underneath the OU vitality chart, defaulting to the top 5 Societies by
latest count — a "Filter societies" panel lets you swap in any other
combination, up to 8 at once (more than that stops being distinguishable
by color). Skipped entirely if `Member Detail View.csv` isn't present
that run.

### Filtering and exporting: "Export current view"

The dashboard's filter bar is the one place to choose what you look at and
what you export:

- search, **University**, **Society**;
- **Vitality**: any, meeting full vitality, not meeting it, missing one
  requirement, missing two or more;
- **OU types**: Student Branches, Chapters, Affinity Groups;
- **Council** and **Section**, on the whole-Region dashboards (Region 9
  and the worldwide ones). Once a Section is picked, an **Open Section
  dashboard** link next to the filter opens that Section's own, lighter
  page with the other filters carried over.

**Rebates <year>** is a tab with the Student Branches that qualify for that
year's rebate: at least 12 members on 31 December of the previous year, at
least 4 reported events held in the previous year, Chair and Counselor, and the
year's Annual Plan submitted. It is separate from vitality and is not part of
"Export current view". From 1 November to 15 March each run refreshes
`rebates_<year>.csv` (no personal data), so events reported late still count;
from January on, the member counts stay at December's last run, so run it on 31
December (`./run_all.sh` and `./run_all.sh --global`). Without a file saved
before 1 January there is no tab for that year. Student Branches created from 1
January on don't apply for that year's rebate and are not listed. The tab shows
the rebate of the dashboard's own `VITALITY_YEAR`, so in November and December
the next one is saved but not shown yet. After 15 March the tab keeps showing
the last saved file. Without that year's Annual Plans
(`global/data/Annual Plans.csv`, fetched by `./run_all.sh`), runs until 31
December still save the member counts, and later ones leave the file as it was. Until 15 March a 20-second notification offers the tab
on each visit, until the visitor opens or closes it (asked separately on the
Colombia, Region 9 and worldwide dashboards).

A Student Branch is **eligible** when it had 12 or more members on 31 December;
gaining or losing members later changes nothing. Its requirements are
**complete** once it also has the 4 reported events, Chair and Counselor, and
the Annual Plan. Events held in the previous year can still be created and
reported until 15 March.

**Rebate Quick Wins** lists the eligible Student Branches one requirement away from
that rebate. The first rebate shown is 2027's; 2026 pages have no rebates tabs.

### Closing a year

1. On 31 December run `./run_all.sh` and `./run_all.sh --global` (before 19:00
   in Colombia: the worldwide run goes by UTC).
2. `python3 close_year.py` copies the published pages into `<year>/`, served at
   `/<year>/` and linked from the current pages, and the raw exports into the
   git-ignored `archive/<year>-close/`. It never overwrites a closed year.
3. Commit `<year>/` and the `rebates_<year + 1>.csv` files (repo root,
   `r9/dashboards/`, `global/dashboards/`), then set `VITALITY_YEAR` in
   `generate_vitality_report.py` to the new year and run both commands again.

The tables, the tiles at the top and the member counts all follow the
filters. Tables list the OUs with the most members first; clicking the
**Members** header flips the order. The filters are kept in the page
address, so a filtered view can be bookmarked or shared. The top right
corner shows when the page was generated (local time of the run).

**Export current view** then exports exactly the rows on screen, in the
order shown:

1. **One report per:** nothing (a single report), Student Branch (its
   checklist plus its Chapters and Affinity Groups), Section, Council or
   Society. Optionally, list Chapters and Affinity Groups under their
   Student Branch inside each report (matched by university; this regroups
   rows instead of keeping the on-screen order).
2. **Download PDFs:** one PDF per group in a ZIP, named by OU code and
   name (`STB12991 - Universidad de los Andes.pdf`) so each can be emailed
   on its own, with one folder per Section when Student Branch reports
   span several. Each PDF says which filters it was made with. Or
   **Download CSV** (the view, with the group as a column) or **Print**.
   "Full data (CSV)" is the complete `vitality_report.csv`.

Typical uses:

| Who | Filters | One report per |
| --- | --- | --- |
| SSAC sending each Student Branch its status | none | Student Branch |
| Section Chair / SSAC | Section | Nothing, with Chapters/AGs under their branch |
| Region / Section SAC, branches only | OU types: Student Branches | Section |
| Chapter chair | Society, OU types: Chapters | Nothing |
| Recognition | Vitality: meeting full vitality | Nothing or Section |
| Follow-up | Vitality: missing one requirement | Nothing or Section |

The PDFs are built in the browser (no install, works on the published
site). For Chromium-rendered PDFs from the command line, see
`automations/export_report_pdfs.py` (`./run_all.sh --pdfs` runs it after
a full refresh).

`university_report.html` and `society_report.html` are still written:
print-friendly, one page per university/society (click a name in the
table of contents to print just that page). They are always light-themed,
since they're meant to be printed.

The raw exports contain personal data (officer names, emails, phone
numbers) and are **git-ignored** — only the generated, aggregated
`vitality_report.csv` and `vitality_dashboard.html` are committed and
published.

## Exporting the source data

You'll need four CSV files, placed in this directory with the exact names
below. All of them come from vTools (https://vtools.ieee.org) — exact menu
wording can shift between vTools UI versions, so use the column list to
confirm you've got the right report if the navigation looks different.

To fetch these (plus the optional `Member Detail View.csv`) without
clicking through the portals by hand each time, see `automations/README.md`
— browser-automation scripts that replicate the same exports. Once you've
done the one-time setup/login there, `./run_all.sh` from the project root
runs the whole pipeline in one shot: fetch every source file, then
regenerate the report, dashboard, and every downstream tool
(`ou_outreach/`, `officer_terms/`, `member_society_lookup/`) — the
one command to run periodically. `ou_outreach/` and `officer_terms/`
write officer names/emails to a local CSV each time — same as running them
by hand, those files stay git-ignored (see their sections below).

1. **`Student Branch and Member Count.csv`** and
   **`Student Branch Chapters and Affinity Group Member Count.csv`**

   In **IEEE OU Analytics** → **Geo OU Analysis** → **Student Branch
   Summary** tab, download the two available crosstab CSVs and save/rename
   them to the two filenames above (one is the Student Branch–level
   crosstab, the other the Chapter/Affinity-Group–level crosstab).
   Must include: `Student Branch` / `Student Branch Chapter`,
   `Student Branch SPO ID` / `Student Branch Chapter SPO ID`,
   `School Name`, `Count of SB Attendees` / `Count of SB Chapter Attendees`.

2. **`Volunteer List by OU.csv`**

   In **IEEE OU Analytics** → **Volunteer Positions & History** →
   **Volunteer Positions**, filter to:
   - OU Type: `STB`, `SBC`, `Affinity` (all three)
   - OU Position Status: `Filled`
   - Officer Position Status: `Active`

   Do **not** filter by Section: that filters on the officer's own Section
   and drops officers of Colombia OUs registered elsewhere, who still count.
   `./run_all.sh` exports every Region and keeps the Colombia OUs with
   `automations/scope_volunteers.py`.

   Then export/download the results. Must include: `OU Name`,
   `OU SPO ID`, `OU Position`, `OU Position Status`.

3. **Any `*Events*.csv` file** (e.g. `IEEE_vTools_Events.csv`)

   Go to https://events.vtools.ieee.org/events/search, click
   **Advanced Search**, and set:
   - Region: `R9 - Latin America - Region`
   - Section: `R90705 - Colombia Section` (or your own section)
   - Event Date & Time → **After**: `31 Dec 2025 12:00 PM` (i.e. the day
     before `VITALITY_YEAR` starts, or a year earlier until 15 March, since
     the open rebate needs the previous year's events — leave **Before** empty)
   - Leave `Virtual?`, `Reported?`, `Registration Open?` and `Draft?`
     unchecked, so the export includes both reported **and** unreported
     events — the script needs both to compute the "unreported" detail.

   Then click **Search** and download/export the results. The filename
   just needs "Events" somewhere in it; the script picks the most recently
   modified file matching that pattern. Must include: `Event Date`,
   `Event Category`, `SPOID` (comma-separated list when an event has
   multiple co-hosts), `Reported On` (comma-separated, one per SPOID;
   `N/A` means that event hasn't been reported yet), `Cancelled` (`1`/`0`).

These are vTools's native tab-delimited, UTF-16 exports for the first three
reports (Excel-oriented) and a standard UTF-8 CSV for the events export —
save them as downloaded, no reformatting needed.

### Event categories

This is the static JSON of the event categories used by vTools:
```json
{"data":[{"type":"categories","id":"1","attributes":{"id":1,"name":"Professional","archived":false,"subcategories":[{"id":1,"name":"Continuing Education","category_id":1,"archived":false},{"id":2,"name":"Professional Development","category_id":1,"archived":false},{"id":3,"name":"Industry Relations","category_id":1,"archived":false},{"id":4,"name":"Professional (Other)","category_id":1,"archived":false}]}},{"type":"categories","id":"2","attributes":{"id":2,"name":"Technical","archived":false,"subcategories":[]}},{"type":"categories","id":"3","attributes":{"id":3,"name":"Nontechnical","archived":false,"subcategories":[{"id":5,"name":"Social","category_id":3,"archived":false},{"id":6,"name":"Awards Dinner","category_id":3,"archived":false},{"id":7,"name":"Pre-University Activities","category_id":3,"archived":false},{"id":8,"name":"Nontechnical (Other)","category_id":3,"archived":false}]}},{"type":"categories","id":"4","attributes":{"id":4,"name":"Administrative","archived":false,"subcategories":[{"id":9,"name":"ExCom","category_id":4,"archived":false},{"id":10,"name":"Officer Training","category_id":4,"archived":false}]}},{"type":"categories","id":"5","attributes":{"id":5,"name":"Humanitarian","archived":false,"subcategories":[{"id":11,"name":"SIGHT","category_id":5,"archived":false},{"id":12,"name":"Other","category_id":5,"archived":false}]}},{"type":"categories","id":"6","attributes":{"id":6,"name":"Pre-U STEM Program","archived":false,"subcategories":[{"id":13,"name":"Camp","category_id":6,"archived":false},{"id":14,"name":"Career Day","category_id":6,"archived":false},{"id":15,"name":"Competition/STEM Fairs","category_id":6,"archived":false},{"id":16,"name":"Girls in STEM","category_id":6,"archived":false},{"id":17,"name":"Industry/Company Tour","category_id":6,"archived":false},{"id":18,"name":"Mentoring","category_id":6,"archived":false},{"id":19,"name":"Parent Program","category_id":6,"archived":false},{"id":20,"name":"Student Workshop","category_id":6,"archived":false},{"id":21,"name":"Teacher Workshop","category_id":6,"archived":false}]}}],"meta":{"version":"vTools Api::V8","messages":[]}}
```

## Running

With the four CSVs in place:

```sh
python3 generate_vitality_report.py
```

This writes `vitality_report.csv` and `vitality_dashboard.html` in this
directory. Open the HTML file directly in a browser to explore it, or
commit and push it — the GitHub Actions workflow in
`.github/workflows/pages.yml` redeploys GitHub Pages from
`vitality_dashboard.html` on every push to `main`.

### Region 9 dashboards, one per Section

`r9/generate_r9_vitality.py` runs the same evaluation over region-wide
exports and splits the result per Section, so nobody has to open the
whole region (about 2,000 OUs) unless they want to. It reads these from
`r9/R9 Data/` (same formats as above, exported for the whole region),
which `./run_all.sh` fetches for you:

- `Student Branch and Member Count.csv`
- `Student Branch Chapters and Affinity Group Member Count.csv`
- `Volunteer List by OU.csv` (region-wide, including Affinity Group
  officers; the older "with Region & Section" variant omits them, so every
  Affinity Group reads as having no officers. Past officers, if listed, are
  ignored by the loader). This export misses officers whose own membership
  is outside Region 9, so when `global/data/Volunteer List by OU.csv` exists
  and is at least as fresh (`./run_all.sh` fetches it every run), it is read instead
- Any `*Events*.csv`

```sh
python3 r9/generate_r9_vitality.py
```

This writes `r9/dashboards/index.html` (a Section picker grouped by
Council), `r9/dashboards/region/` (the whole region) and one
`r9/dashboards/<section-slug>/` per Section, each with the same
`index.html` / `vitality_report.csv` / `vitality_history.csv` /
printable reports the root pipeline produces. The whole-region dashboard
("Open whole region") also filters by Council and Section and can split an
export by them, e.g. one PDF per Student Branch for the whole region lands
in one folder per Section. Every dashboard has a
Section switcher under its title. Member-level trends (society
memberships, membership grades) are not computed for R9.

`./run_all.sh` does this too: it fetches the three Tableau files above
(saved login required) and the region's events from the public vTools feed
(no login, about 4 minutes), then runs `r9/generate_r9_vitality.py`.

#### R9 SAC outreach sheet

One row per Section and Council for the R9 SAC spreadsheet (OU Name, Chair/
SSAC/SSR emails, Student Branches met/total, % vitality, report link):

```sh
python3 r9/generate_section_sheet.py        # writes r9/section_sheet.csv (emails: git-ignored)
```

It needs `r9/R9 Data/Section Officers.csv` (fetched by `./run_all.sh`, preset
`volunteer_positions_r9_section_officers`) and only lists OK-to-Contact
volunteers. For the Report Link column, export and upload the per-Section
PDFs (see `automations/README.md`, "Upload reports to Google Drive"), then
re-run the command above and import `r9/section_sheet.csv` into a new tab.

The Pages workflow publishes `r9/dashboards/` as-is under `/beta_r9/`
(so `<pages-url>/beta_r9/` is the Section picker), on every push to
`main` that touches that folder.

### Worldwide dashboards: Region, Council, Section

`global/generate_global_vitality.py` runs the same evaluation over every
Student Branch, Chapter and Affinity Group in IEEE (about 12,000 OUs, 10
Regions, 340 Sections). It reads `global/data/` (git-ignored), which
`./run_all.sh --global` fetches for you:

- `Student Branch and Member Count.csv` and `Student Branch Chapters and
  Affinity Group Member Count.csv`: the GeoOUAnalysis crosstabs with no
  filter applied
- `Volunteer List by OU.csv` (Tableau REST API with a personal access
  token, `automations/volunteers_api_export.py`; a manual download named `Volunteer List by OU with Region & Section.csv` is
  also accepted). The worldwide export lists empty seats as `Vacant` rows;
  the loader skips them
- Any `*Events*.csv`: every vTools event since January 1st, from the Events
  List API (`python3 automations/vtools_feed_export.py --all --out ...`, no
  login, paginated, about 43,000 events in about 5 minutes)

```sh
./run_all.sh --global                      # fetch + build, worldwide only (skips Colombia and Region 9)
python3 global/generate_global_vitality.py  # build only, from global/data/
```

This writes `global/dashboards/index.html` (a picker: each Region, its
Councils and their Sections), one dashboard per Region in
`global/dashboards/r1/` .. `r10/` and one per Section in
`global/dashboards/<region>/<section-slug>/`, each with the same files as
the R9 ones. A Council has no directory of its own: its name in the picker
opens the Region dashboard with the Council filter preselected
(`r9/index.html?council=Andean+Council`), so filters and "Export current
view" work on it. A full whole-world dashboard would be a page of about
40 MB, so `global/dashboards/explore/` is a lighter one: filter by Region,
Council, Section, Society, OU type or Vitality; each table shows 100 units at a
time, and the matching ones download as CSV. PDFs, the Drive upload and the SAC sheet remain
R9-only. The Pages workflow publishes the folder under `/beta_global/`.

Each run rewrites about 160 MB of generated files and appends about 24,000
history rows, so commit a worldwide refresh only when you want it
published.

### Quick guide: which export to run

Run `python3 generate_vitality_report.py` and `python3 r9/generate_r9_vitality.py`
first (or `./run_all.sh`), then pick one. PDF commands use
`automations/.venv/bin/python` (one-time setup in `automations/README.md`).

| I want | Command |
|--------|---------|
| One PDF per Student Branch, Colombia | `python automations/export_report_pdfs.py` |
| One PDF per R9 Section, biggest branches first | `python automations/export_report_pdfs.py --r9-only --scope region --group section --types branch --sort-members` |
| One PDF per R9 Council, biggest branches first | `python automations/export_report_pdfs.py --r9-only --scope region --group council --types branch --sort-members` |
| Upload those PDFs to Drive (needs the Section and Council exports above) | `python automations/upload_reports.py upload` |
| R9 SAC sheet CSV (emails, % vitality, report links) | `python3 r9/generate_section_sheet.py` (after the upload, to fill Report Link) |
| Everything, fetched fresh | `./run_all.sh` (add `--pdfs` for the PDFs) |

## OU revitalization outreach

Everything for this lives in `ou_outreach/`. `generate_ou_outreach.py`
(run after `generate_vitality_report.py`, since it reuses the same source
CSVs) builds a contact list for every Student Branch, Chapter and Affinity
Group that doesn't meet all 3 vitality requirements:

```sh
python3 ou_outreach/generate_ou_outreach.py
```

This writes `ou_outreach/ou_outreach.csv` — one row per
non-compliant OU, with its officer emails, its parent Student Branch's
Chair/Counselor emails (Chapters and Affinity Groups), which specific requirements it's
missing, and a ready-to-use deduped recipient list. **This file contains
personal data and is git-ignored — never commit it.**

The Apps Script that sends the email from a Google Sheet was handed off and
is no longer kept in this repo. It reads this CSV from a tab named `Outreach`,
so keep the column names stable. OUs with zero contactable officers need manual
follow-up.

## Officer succession & term limits

`officer_terms/generate_officer_terms.py` flags elected officer positions
(Chair, Vice Chair, Secretary, Treasurer, Webmaster — Counselor/Advisor are
appointed, not elected, so they're excluded) that need attention:

```sh
python3 officer_terms/generate_officer_terms.py
```

This writes `officer_terms/officer_terms.csv` — one row per (OU, officer)
pair that's either:

- **due for succession**: `Position End` is within 90 days (`SUCCESSION_ALERT_DAYS`
  in the script), so an election should be organized before the seat goes
  vacant, or
- **past the term limit**: the officer has held the position 2+ years
  (`TERM_LIMIT_YEARS`) since `Position Start`, regardless of what
  `Position End` says.

Sorted most-urgent first. **This file contains personal data and is
git-ignored — never commit it.**

## Members per OU

`ou_members/generate_ou_members.py` lists who belongs to each Student
Branch, Chapter and Affinity Group. It reads `Students Detailed View.csv`
(Tableau Students -> Detail, one row per student member; fetch it with
`tableau_export.py export-preset students_detail`) plus the two member-count
exports. A member belongs to a Branch when their School Name matches it, and
to a Chapter or Affinity Group when one of their society, council, technical
community or SIG codes also matches the OU's code (`PE31` = `MEMPE031`, `WIE`
= `MEMWIE050`, `SIGHT` = `MEMSIGHT`). It writes `ou_members/ou_members.csv`
(**names, emails, phones: git-ignored, never commit it**) and prints every
OU whose computed count differs from vTools's own count.

```sh
python3 ou_members/generate_ou_members.py
```

## Society membership lookup

Given a list of IEEE membership numbers (e.g. an event's registration list,
or an OU's roster), `member_society_lookup/generate_member_society_lookup.py`
counts how many belong to each IEEE Society — useful for answering "how many
Society X members were at this event/OU?".

It reads `Member Detail View.csv` (vTools's per-member export, placed in
this directory — same native UTF-16 tab-delimited format as the other raw
exports). **This file contains personal data (name, email, address, phone)
and is git-ignored — never commit it.**

Every run writes `member_society_lookup/lookup.html`, a self-contained local
page with a paste-a-list-and-count UI — open it directly in a browser instead
of using the CLI. It embeds only {membership number: society list} pairs (no
names/emails/anything else), but that's still a per-member identifier for
every member in the export, so **this file is also git-ignored and must
never be committed or published** — unlike `vitality_dashboard.html`, it's
not meant to go on GitHub Pages.

```sh
python3 member_society_lookup/generate_member_society_lookup.py            # just (re)build lookup.html
python3 member_society_lookup/generate_member_society_lookup.py 0001 0002 0003  # also print a CLI report
python3 member_society_lookup/generate_member_society_lookup.py --file numbers.txt
```
