# Changelog

Notable changes to this project. Format loosely follows
[Keep a Changelog](https://keepachangelog.com/), dated by day rather than by
version since this project doesn't cut releases.

## 2027-01-01

### Added

- The Rebates tab opens with three charts that follow the filters: all Student
  Branches by rebate status, eligible against not eligible, and how many
  eligible branches have their requirements complete. Each chart, or the three
  together, downloads as JPG or PDF with the scope, filters and data date.

### Changed

- In the Rebates tab, "eligible" now means having 12 or more members on 31
  December, whatever else is missing. "Requirements Met" is now "Rebate
  Status": requirements complete, eligible (with what it still needs) or not
  eligible. The `Eligible` column of `rebates_<year>.csv` follows the same rule.
- The Rebates members column names its year ("2026 Members"), and Rebate Quick
  Wins lists only eligible branches.
- The rebates notification is answered separately on the Colombia, Region 9 and
  worldwide dashboards.

## 2026-12-30

### Added

- **Filter all units worldwide** (`global/dashboards/explore/`): one light page
  over every Student Branch, Chapter and Affinity Group. Choose Region,
  Council, Section, Society, OU type or Vitality; each table lists 100 units
  at a time, and the matching ones download as CSV.

### Fixed

- The events download no longer stops when vTools fails on a broken event
  record: it skips that event with a warning, and still stops on an outage.

## 2026-12-29

### Added

- **Rebates <year>** tab (Colombia, Region 9 and worldwide dashboards): which
  Student Branches qualify for the rebate, from 31 December members, the
  previous year's reported events, Chair and Counselor, and the submitted
  Annual Plan. It refreshes until 15 March and then stays as it was;
  `rebates_<year>.csv` holds the data. Members are never updated after 31
  December, and Student Branches created from 1 January on don't apply for
  that year. Each dashboard shows only the rebate of
  its own vitality year; the next one is saved from 1 November and shown once
  `VITALITY_YEAR` moves on. Until the deadline, a notification
  offers the tab for 20 seconds and explains how it differs from vitality.
- **Rebate Quick Wins** tab: the Student Branches one requirement away from the
  rebate, and what each one needs.
- `close_year.py` archives a finished year: the published pages go to
  `<year>/`, served at `/<year>/` on GitHub and GitLab Pages and linked from
  the current pages.

### Changed

- Vitality counts only events held in `VITALITY_YEAR` (it used to be that year
  or later), and the OU Vitality trend shows only that year.
- The Annual Plan moved to the Rebates tab: the "Show Annual Plan" checkbox,
  its export column and the `Annual Plan Year` and `Annual Plan` columns of
  `vitality_report.csv` are gone.
- The events file is now `IEEE_vTools_Events.csv`, without the year.
- `chapter_outreach/` is now `ou_outreach/` and covers every student OU that
  misses a requirement (Student Branches and Affinity Groups besides
  Chapters), each checked against its own thresholds. The list is
  `ou_outreach.csv`, with `OU Name`, `OU Type`, `OU SPO ID`, `Events` and
  `Officer Contacts` columns replacing the `Chapter ...` ones.
- The Apps Script that sends the outreach email was handed off and is no longer
  kept in this repo.

## 2026-12-21

### Added

- Optional **Annual Plan** column in the Student Branch table (Colombia,
  Region 9 and worldwide dashboards): whether each branch submitted its
  Annual Plan for the reporting year (2027) and whether the Chair and
  Counselor signed it. Off by default; the "Show Annual Plan" checkbox shows
  it and adds it to the "Export current view" CSV and Excel files. It does not
  affect vitality. `vitality_report.csv` gets `Annual Plan Year` and
  `Annual Plan` columns.
- `automations/annual_plans_export.py` fetches the plans from vTools Student
  Branch Reporting behind the IEEE SSO, every Region in one request, and saves
  no names, emails or finances. `./run_all.sh` runs it; if it fails, the run
  continues and the dashboards leave the column out.

### Fixed

- The automatic IEEE login retries once when the sign-in page load is aborted.

## 2026-12-17

### Changed

- `./run_all.sh` now fetches the all-Regions officer list through the
  Tableau REST API with an OU Analytics personal access token
  (`OU_ANALYTICS_PAT_NAME`/`OU_ANALYTICS_PAT` in `.envrc`) instead of
  replaying the browser session. The new `automations/volunteers_api_export.py`
  strips the API's space-padded header names (an unstripped
  `"Volunteer Position Status "` would have counted past officers as
  current, and names/emails would have read empty) and refuses to write a
  file missing a required column. The other Tableau exports still use SSO.

### Security

- `./run_all.sh` refuses an `.envrc` other users can read and no longer
  exports its variables to every step: the SSO password goes only to the
  login and the token only to the officer fetch.

## 2026-12-03

### Fixed

- `./run_all.sh` no longer fetches the Colombia and Region 9 member counts
  with index-based Tableau filters. The Region list's order shifted, so
  index 8 became Region 8: the Colombia step failed with "The crosstab has
  no data" and the Region 9 step silently fetched Region 8. It now exports
  the Student Branch Summary unfiltered once into `global/data/` and cuts it
  by Section/Region name with the new `automations/scope_branch_summary.py`,
  which refuses to write an empty cut. The `student_branch_summary` and
  `student_branch_summary_r9` presets are removed.

## 2026-11-27

### Changed

- `./run_all.sh --global` now runs only the worldwide steps (Branch Summary,
  all-Regions volunteers, every event, `global/dashboards/`) and skips every
  Colombia and Region 9 fetch and dashboard. It can't be combined with
  `--pdfs`, `--drive-folder` or `--colombia`.

### Fixed

- Re-running the pipeline on the same day now replaces that day's rows in
  `vitality_history.csv`, `society_membership_history.csv` and
  `membership_type_history.csv` (root and every `r9/` scope) instead of
  skipping, so an evening refresh corrects the morning snapshot in the
  Trends tab. The files are rewritten through a temp file, so a crash can't
  truncate them.
- `automations/scope_volunteers.py` exits with an error instead of
  overwriting `Volunteer List by OU.csv` when the worldwide export has no
  officer rows for our OUs (e.g. a header-only download), which stops
  `./run_all.sh` before every OU is reported as missing its officers.
- An event with an empty "Reported On" cell now counts as unreported (it
  used to count as reported).
- The `MIN_EVENT_YEAR` cutoff now uses Bogotá time instead of UTC (Colombia,
  Region 9, chapter outreach), so an event on the evening of 31 December
  no longer counts toward the next year. The worldwide dashboards keep UTC.
- Every data block inlined into the dashboard's `<script>` tags is now
  escaped against `</script>` (only the export data was before).
- The IEEE GitLab Pages mirror now also publishes the worldwide dashboards
  at `/beta_global/`, like GitHub Pages.

## 2026-11-26

### Added

- `./run_all.sh --colombia` runs only the Colombia steps, skipping every
  Region 9 fetch and dashboard (with `--pdfs`, only the Colombia PDFs).

## 2026-11-25

### Added

- `./run_all.sh --drive-folder` also uploads `r9/branch_sheet.csv`: one row
  per Region 9 Student Branch with University, SPOID, Section, Total Members,
  2026 Events, Chair, Counselor and Vitality 2026 (full vitality), made by
  `r9/generate_section_sheet.py`.

## 2026-11-23

### Fixed

- Officers registered outside the OU's own Section or Region now count
  (e.g. the Andes SSC37 Chapter Advisor, a member of R6): `./run_all.sh`
  fetches the all-Regions volunteer export every run, the R9 dashboards read
  it, and the new `automations/scope_volunteers.py` cuts it to the Colombia
  OUs for the root dashboard and tools.

## 2026-11-22

### Added

- `ou_members/generate_ou_members.py`: lists who belongs to each Student
  Branch, Chapter and Affinity Group (by School Name plus the OU's society,
  council or SIG code) into a git-ignored `ou_members/ou_members.csv`, and
  reports every OU whose computed count differs from vTools's. Fed by the new
  `students_detail` Tableau preset (`Students Detailed View.csv`), which
  `./run_all.sh` now fetches and runs.

- `tableau_export.py login` and `vtools_export.py login` fill in the IEEE SSO
  form automatically when `IEEE_EMAIL` and `IEEE_PASSWORD` are set (e.g.
  exported from a git-ignored `.envrc`); without them they still wait for a
  manual login.
- `./run_all.sh` loads `.envrc` when present and, if both variables are
  set, runs the Tableau login automatically before fetching.

## 2026-11-18

### Added

- "Export current view" has a **Download Excel** button beside Download CSV:
  same rows, columns and order, as a one-sheet `.xlsx` (built in the browser
  with the existing ZIP writer, no library). Member and event counts are
  numeric cells.

### Changed

- `./run_all.sh --drive-folder <url>` now also uploads `r9/section_sheet.csv` to
  the top of that Drive folder (`upload_reports.py upload-sheet`), updated in
  place on re-runs. It holds officer emails, so keep the folder's sharing tight.

## 2026-11-13

### Added

- Worldwide dashboards (beta). `global/generate_global_vitality.py` reads the
  unfiltered exports in `global/data/` and writes `global/dashboards/`: a
  picker of every Region, its Councils and Sections, one dashboard per Region
  and one per Section. A Council opens its Region dashboard with the Council
  filter preselected. Published under `/beta_global/`; `./run_all.sh --global`
  fetches the data and builds it.
- `vtools_feed_export.py --all` fetches every vTools event worldwide from the
  Events List API (paginated), and the new Tableau preset
  `volunteer_positions_all` exports the officers of every Region.

### Changed

- Region dashboards (R9 and worldwide) show an "Open Section dashboard" link
  next to the Section filter once a Section is picked. It opens that
  Section's own, lighter page and carries the other filters over.
- Every dashboard shows "Generated at <date time>" in its top right corner.
- Every dashboard lists OUs with the most members first by default (it was
  alphabetical), so exports and PDFs follow that order too. Clicking the
  Members header still flips the order, and that in-page sort now moves the
  rows in one step instead of one by one, which froze the Region pages.

### Fixed

- `load_officers()` skips rows whose `OU Position Status` is `Vacant`. The
  worldwide volunteer export lists every empty seat that way, which would
  have counted vacant Chair/Counselor/Advisor seats as filled. No effect on
  the Colombia and Region 9 exports (Filled-only).
- Region 9 dashboards and the SAC sheet no longer miss officers whose own
  membership is outside Region 9. The R9 volunteer preset filters on the
  officer's Region, not the OU's (15 officer rows and 7 wrong verdicts on
  2026-11-13), so `r9/` now reads the worldwide volunteer export
  (`global/data/Volunteer List by OU.csv`) when it exists and is at least as
  fresh as the R9 one. `./run_all.sh --global` fetches it before building the
  R9 dashboards; without `--global` the R9 export is still used.

## 2026-11-11

### Added

- `export_report_pdfs.py --sort-members` orders the rows of each exported PDF by
  members, most first (default stays the dashboard's order). README gains a
  quick guide to which export command to run.
- R9 SAC outreach sheet automation. `r9/generate_section_sheet.py` writes
  `r9/section_sheet.csv` (git-ignored, it holds emails): one row per Section
  and Council, ordered by Student Branch members (most first), with the Chair/SSAC/SSR emails, Student Branches met and total,
  % vitality and the report link, ready to import into the Google Sheet.
  `automations/upload_reports.py` uploads the per-Section PDFs to a Google
  Drive folder (OAuth, `drive` scope; also one PDF per Council, in `Sections/` and `Councils/`
  subfolders, and a Council row's Report Link lists its own report plus its
  Sections' reports; `--folder-url` targets an existing folder, and
  `./run_all.sh --drive-folder <url>` does the whole flow) and prints/saves the links for the
  "Report Link" column. New Tableau preset
  `volunteer_positions_r9_section_officers` and a `./run_all.sh` step fetch
  the Section officers; `./run_all.sh --pdfs` also exports the per-Section
  PDFs.
- Dashboard "By Group" tab: bar chart of the share of units at full vitality
  per Council, Section (R9 pages), Society, University or OU type, with a JPG
  download. It follows
  the active filters.

## 2026-11-06

### Added

- `./run_all.sh` now fetches the Region 9 Tableau exports (members per OU and
  volunteer positions) itself, through two new `tableau_export.py` presets,
  instead of relying on files exported by hand. R9 member counts now stay in
  step with the Colombia export.

### Changed

- **Student Branch Members** replaces "Total Members" in exported reports and
  the printed University and Society reports. It adds up Student Branch counts
  only (these include professional members, not just students), since summing
  Chapters and Affinity Groups too counted the same people more than once. A report without Student Branches shows that OU's "Members"
  if it covers a single OU, and no member total otherwise.

## 2026-11-05

### Added

- **Export current view** on every dashboard: one button in the filter bar
  that exports exactly the rows on screen, in the order shown (e.g. after
  sorting by members). A dialog splits it into one report, or one per
  Student Branch, Section, Council or Society, optionally with Chapters and
  Affinity Groups listed under their Student Branch, then downloads one PDF
  per group (ZIP, named by OU code and name, folders per Section), a CSV of
  the view, or prints it. Each PDF lists the filters it was made with.
- **New dashboard filters:** Vitality (meeting it, not meeting it, missing
  one requirement, missing two or more), OU types (Student Branches,
  Chapters, Affinity Groups) and, on the R9 whole-region dashboard, Council
  and Section. Like University/Society/search they filter the tables and
  are kept in the URL; the summary tiles and the Quick Wins count now follow
  every filter too.

### Changed

- `automations/export_report_pdfs.py` drives a dashboard's export instead of
  the report builder (same `--group`/`--types`/`--status`/`--section` ...
  options; `--nest` replaces `--flat`, since exports now keep the
  dashboard's order by default).

### Removed

- The report builder page (`report_builder.html`), the dashboards' Export
  bar with its one-click exports, and the export links on the R9 Section
  picker: all replaced by **Export current view**.

### Fixed

- **R9 Affinity Group officers**: the Region 9 dashboards now read
  `Volunteer List by OU.csv`, which includes Affinity Group officers. The
  previous export had none, so every Affinity Group reported a missing Chair
  and Advisor.
- `normalize_position()` folds `SIGHT Group Chair` to `Chair`, so SIGHT groups
  whose only chair title is that one no longer report a missing Chair.
- **R9 Affinity Group trend**: removed the 2026-10-30 and 2026-11-04 Affinity
  Group history rows, which reported 0% only because that export had no
  Affinity Group officers (the chart now shows no value for those dates), and
  recomputed the 2026-09-21 rows from their source exports with the fix above.

## 2026-11-04

### Added

- **Report builder** (`report_builder.html`, `build_report_builder()`): one
  page for every printable report and export, replacing per-report links.
  Written for the root and every `r9/dashboards/` scope.
  1. **Which OUs:** Council, Section, Student Branch / university, Society,
     OU types (Student Branches, Chapters, Affinity Groups), vitality (all,
     meeting it, not meeting it, missing one requirement, missing two or
     more) and search.
  2. **How to split it:** one report, or one per Student Branch (its
     checklist plus its Chapters and Affinity Groups), Section, Council or
     Society. Optionally, Chapters and Affinity Groups are listed under
     their Student Branch inside each report, with a per-university summary.
  3. **Export:** one PDF per group in a ZIP, a single PDF when there is one
     group, a CSV of the selection (with the group as a column), or print.
     PDFs are named by OU code and name (`STB12991 - Universidad de los
     Andes.pdf`), with one folder per Section when Student Branch reports
     span several, and each is labelled with the filters it was made with.

  Presets set the controls for the common jobs: one report per Student
  Branch (SSACs), Section reports by Student Branch (Section Chairs), Student
  Branches only by Section (Region SACs), the Chapters of one Society
  (chapter chairs), OUs meeting vitality (recognition), and quick wins
  (missing one requirement). Every control is kept in the URL, so a
  configured report can be bookmarked or shared, and `?download=pdf` starts
  the export on open.

  PDFs are built in the browser by a small dependency-free writer
  (`dashboard_assets/report_export.js`: Helvetica text, tables, bars, page
  colors), so it works on the published site. All 537 Region 9 Student
  Branch PDFs take about 3 seconds.
- **Export bar** on every dashboard: "Export reports" opens the builder
  with the dashboard's current University, Society and search filters, next
  to "Full data (CSV)". The Region 9 Section picker gets the same for the
  whole region and an "Export" link per Section.
- **One-click exports** on every dashboard's Export bar and on the Region 9
  Section picker ("Download for the whole region"): one PDF per Student
  Branch, Section reports by Student Branch, Student Branches only, OUs
  meeting vitality, and quick wins. Each opens the report builder with that
  setup (plus the dashboard's current filters) and downloads straight away.
  The splits are by Section where a page covers several.
- **`./run_all.sh` also rebuilds Region 9** when the three region-wide
  Tableau exports are in `r9/R9 Data/`. It refreshes the region's vTools
  events from the public feed (no login, about 4 minutes) and runs
  `r9/generate_r9_vitality.py`; otherwise it says which files are missing
  and skips it. With `--pdfs` it also exports one PDF per Student Branch
  for the whole region.
- **`automations/export_report_pdfs.py`** (and `./run_all.sh --pdfs`): the
  same exports from the command line with Chromium rendering. It opens the
  builder with the given options (`--group`, `--types`, `--status`,
  `--section`, ...) and saves each report as a PDF, plus a ZIP, under the
  git-ignored `report_pdfs/<date>/`. `--r9` covers every Region 9 scope.

### Fixed

- **Printing a single University/Society page also printed the table of
  contents** (and a trailing blank page). Single-page prints now contain
  only that group, and printed tables are denser with the header repeated
  on each sheet.
- University/Society report anchors fold accents (`Bogotá` → `bogota`) and
  get a numeric suffix if two names collide.
- `./run_all.sh --help` no longer prints the script's `set -euo pipefail`
  line.

## 2026-10-26

### Fixed

- **`run_all.sh` step 1 exported every OU worldwide** (~12k instead of
  Colombia's ~300): the Student Branch Summary export applied no filters
  and relied on the view's default. New `student_branch_summary` preset
  (Section = Colombia, Region = R9) and an `export --filters <preset>`
  option apply them before both crosstabs are downloaded. This also broke
  step 4: the events feed got ~12k SPOIDs in one URL and dropped the
  connection.

## 2026-10-19

### Added

- **Test suite** (`tests/test_dashboard.py`, run with
  `python3 -m unittest discover tests`): stdlib-only tests on synthetic
  fixtures covering the source loaders, `evaluate`, the trend loaders,
  promotion detection, the shared lookup helpers, and a `build_dashboard`
  smoke test (placeholders filled, assets inlined, inline JS parses). A
  GitHub Actions workflow (`.github/workflows/tests.yml`) runs them on every
  pull request and every push to `main`.

## 2026-10-17

### Added

- **vTools Events feed export** (`automations/vtools_feed_export.py`): fetches
  events from vTools's public Events feed API (no login, stdlib only) and
  writes a CSV in the format `load_events()` reads, as an alternative to
  `vtools_export.py`. Per-OU reported event counts match the advanced-search
  download; the feed omits cancelled events and future ones, which never
  counted anyway. `--ou-universe` (or `--spoids`) limits the fetch to the
  events those OUs host or co-host, ~20 s instead of ~4 min for all of R9.

## 2026-10-14

### Added

- **IEEE GitLab mirror** (`.github/workflows/mirror.yml`): every push to
  `main` and every tag is pushed to the project on `opensource.ieee.org`.
  One-way: GitHub stays the source of truth and the GitLab copy is
  read-only. Needs the `IEEE_GITLAB_TOKEN` repository secret (a GitLab
  project access token with `write_repository`).
- **GitLab Pages deploy** (`.gitlab-ci.yml`): publishes the same site as the
  GitHub Pages workflow (dashboard, reports, CSV, and the Region 9 beta under
  `/beta_r9/`) from the GitLab copy, so the dashboard is also available on
  IEEE's instance.

## 2026-09-28

### Added

- **Officer lookup tool** (`officer_lookup/generate_officer_lookup.py`): given
  a list of IEEE membership numbers, reports which of them hold an officer
  position, in which OU and OU type, plus a breakdown by OU type and position.
  Reads `Volunteer List by OU.csv` and writes `officer_lookup/lookup.html`, a
  local paste-a-list page. It embeds membership number to position pairs, so
  it is git-ignored and never published.

## 2026-09-21

### Added

- **Region 9 dashboards** (`r9/generate_r9_vitality.py`): runs the existing
  evaluation over region-wide vTools exports in `r9/R9 Data/` (git-ignored)
  and writes one dashboard per Section plus a whole-region one under
  `r9/dashboards/`, with a Council-grouped Section picker as the landing
  page. Scope is OU vitality only; `Member Detail View.csv` is not read, so
  the society and grade trend cards stay empty.
- GitHub Pages now also publishes `r9/dashboards/` under `/beta_r9/`
  (`.github/workflows/pages.yml`).

### Changed

- The root loaders and `build_dashboard()` gained optional keyword
  parameters (input paths, `title`, `nav_html`) so `r9/` can reuse them. The
  defaults reproduce the Colombia output unchanged. `OU` now carries
  `section` and `council`, read from the exports' own columns.
- `load_officers()` skips positions whose `Volunteer Position Status` is not
  `Active`. The region-wide volunteer export also lists past holders, which
  made vacant seats look filled. No effect on the root export, which is
  Active-only.

## 2026-09-11

### Added

- `membership_status_report_2026.md`: a Spanish-language snapshot report of
  Colombia Section OU vitality and membership trends as of 2026-09-10,
  derived from the committed history CSVs (aggregates only).

## 2026-09-01

### Added

- **Membership Grades trend** on the Trends tab: a grouped bar chart of
  Student Member, Graduate Student Member and Member counts per snapshot,
  with a click-to-reveal panel showing promotion counts since the previous
  snapshot (no names).
- **Promotion tracking**: each run diffs every member's grade against
  `member_grade_snapshot.csv` and logs promotions out of Student Member or
  Graduate Student Member. Aggregate counts go to
  `membership_promotions_summary.csv` (committed, no PII); per-member detail
  goes to `membership_grade_changes.csv` and `member_grade_snapshot.csv`
  (git-ignored). The first run only seeds the baseline.
- **Daily archive** of the generated dashboard and reports before each
  overwrite, kept locally in `archive/` (git-ignored).
- Historical backfill from older vTools exports: 4 Membership Grades dates
  and 2 Society Memberships dates back to 2025-09-29, plus an OU Vitality
  snapshot for 2025-12-22 reconstructed from an older officer export
  (`Position Start`/`Position End`) and that year's events cutoff.

### Fixed

- `load_grade_history_trend()` now tells a verified-zero promotion count
  apart from no data for a date, so a confirmed "nothing changed" result can
  fill a gap. Two remaining gaps were filled from real per-member diffs, and
  both windows had zero grade transitions.

### Notes

- The back-estimate of a missing grade from promotion inflow was removed and
  then restored the same day (`884f2c1`, reverted by `00841ef`), so it is
  still in place.

## 2026-08-27

### Changed

- `run_all.sh` gained `-h/--help` and `--login` (runs both interactive
  logins, then exits), and its header now documents the login steps.

## 2026-08-24

### Added

- **`automations/`**: Playwright scripts that fetch the vTools and Tableau
  source CSVs, replacing manual portal clicks. Own `requirements.txt` and
  virtualenv, separate from the stdlib-only report pipeline. Session cookies,
  `.env` and `.venv` are git-ignored.
- **`run_all.sh`**: one-shot pipeline that fetches every source file, then
  regenerates the report, dashboard and all downstream tools.

### Fixed

- `chapter_outreach_email.gs` had `SAC_TEAM_CC` hardcoded with a real name
  and personal email. It now reads from Apps Script's Script Properties, so
  the real value never lives in git. The old value is being scrubbed from
  history separately.

## 2026-08-23

### Added

- **Society membership lookup tool** (`member_society_lookup/`): given a list
  of IEEE membership numbers, counts how many belong to each IEEE Society —
  answers "how many Society X members were at this event/OU?". Reads the new
  `Member Detail View.csv` export (heavy PII: name, email, address, phone —
  git-ignored). Every run writes `member_society_lookup/lookup.html`, a
  self-contained local paste-a-list-and-count page; it embeds only
  `{membership number: society list}` pairs (no names/emails) but is still
  git-ignored, since a membership number is a per-member identifier and this
  file is not meant to be committed or published, unlike every other
  dashboard output.
- **Society Memberships trend chart** on the dashboard's Trends tab: a daily
  snapshot of member counts per IEEE Society (`society_membership_history.csv`
  — aggregate counts only, no PII, safe to commit and publish, unlike the
  source file). Defaults to the top 5 Societies by latest count; a "Filter
  societies" panel lets you pick any other combination, capped at 8 at a time
  (the validated categorical palette's slot count — the fixed 4-step
  status palette's color-blind-safe row extended from 3 to 8 slots,
  `--series-1` through `--series-8`, validated for both light and dark mode).
  Skipped entirely if `Member Detail View.csv` isn't present that run.
- Dashboard's Society filter dropdown now shows full Society names (e.g.
  "IEEE Robotics and Automation Society") instead of raw codes (`RA24`),
  via a new `SOCIETY_MEMBERSHIP_CODES` mapping and `society_display_name()`;
  falls back to the raw code for anything not in the map (Councils like
  `SEN39`/`NANO42`, Affinity Groups `WIE`/`SIGHT`).

### Fixed

- Three Society code/name mappings were wrong or missing, based on what's
  actually in the live `Member Detail View.csv` export rather than the
  generic IEEE Society list: `MEMCT008` is "IEEE Consumer Technology
  Society" (not the old `MEMCE008`/"Consumer Electronics" name), `MEMEP021`
  is "IEEE Electronics Packaging Society" (not `MEMCPMT021`), and
  `MEMSIT030`/"IEEE Society on Social Implications of Technology" was
  missing entirely.
- The OU-name-derived compact society code (e.g. `VT06`) was being computed
  by stripping all leading zeros from the numeric suffix (`006` → `6`)
  instead of zero-padding to 2 digits (`006` → `06`), so several valid
  codes silently failed to match their full name and fell back to the raw
  code in the dashboard filter.
