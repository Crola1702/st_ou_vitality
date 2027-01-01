# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A stdlib-only Python tool that computes IEEE Student Organizational Unit
(OU) "vitality" — whether a Student Branch, Chapter, or Affinity Group
meets IEEE's minimum activity requirements — from four vTools CSV exports,
and publishes the result as CSVs and static, self-contained HTML pages (no
build step, no dependencies, no server). The main dashboard is published
via GitHub Pages.

No package manager, no lockfile — every script is `python3
<script>.py`, stdlib only (`csv`, `html`, `json`, `re`, `datetime`,
`pathlib`, `collections.abc`). The one exception is `automations/`
(playwright-based browser automation to fetch the source CSVs) — it has
its own `requirements.txt` and virtualenv, deliberately kept separate from
the stdlib-only report pipeline.

## Commands

```sh
python3 generate_vitality_report.py                    # main report + dashboard (run first)
python3 ou_outreach/generate_ou_outreach.py   # after the above — reuses its source CSVs
python3 officer_terms/generate_officer_terms.py         # after the above — reuses its source CSVs
python3 r9/generate_r9_vitality.py                      # independent: Region 9 dashboards from r9/R9 Data/
python3 global/generate_global_vitality.py              # independent: worldwide dashboards from global/data/
```

`./run_all.sh` (repo root) runs the whole pipeline in one shot: fetches every
source CSV via `automations/` (assumes its one-time setup/login is already
done — see `automations/README.md`), then runs all of the above plus
`member_society_lookup/generate_member_society_lookup.py`, in dependency
order. The Student Branch Summary (both member-count files) is exported unfiltered into `global/data/` every run and cut by name with `automations/scope_branch_summary.py` (`Section Name` = Colombia Section for the root, `Region Name` = Latin America - Region 9 for `r9/R9 Data/`), since the view's Section/Region filters are index-based and their order shifts. It then fetches the region-wide exports (officers come from the all-Regions volunteer list, fetched every run into `global/data/` through the Tableau REST API with a personal access token by `automations/volunteers_api_export.py`, which strips the API's space-padded header names, and cut down to the Colombia OUs for the root by `automations/scope_volunteers.py`, since the Section/Region-scoped volunteer presets filter on the officer's own Section/Region and miss officers registered elsewhere) and the R9 events from the public feed (`vtools_feed_export.py`, all of R9 by default) into `r9/R9 Data/` and runs `r9/generate_r9_vitality.py`. `ou_outreach/`/`officer_terms/` writing officer names/emails to
a local CSV each run is no different from running them by hand — those
outputs stay git-ignored either way. Does not log in itself — a fetch step
failing with an auth error means the saved session expired; re-run login
and retry.

Tests live in `tests/` (stdlib `unittest`, synthetic fixtures only, no
vTools exports needed): `python3 -m unittest discover tests`. They cover the
loaders, `evaluate`, the trend loaders, promotion detection, and a
`build_dashboard` smoke test (inline JS is syntax-checked with `node` when
installed). For a coverage report, if `coverage` is installed:
`python3 -m coverage run --source=. --omit='tests/*,automations/*,archive/*,old/*' -m unittest discover tests && python3 -m coverage report -m`.
The dashboard's runtime JS behavior is not tested.

There's no lint/build config — also verify changes by
re-running the relevant script and opening the generated HTML in a
browser (the Chrome dev tools skill / `run` skill is the normal way to do
this in a Claude Code session, since `file://` URLs can't be navigated
directly — serve the directory with `python3 -m http.server` instead).

## Changelog

Whenever a new tool or feature is added to the project (a new script,
dashboard card, report, or other user-facing capability), also add an entry
to `CHANGELOG.md` in the same change. Fixes and behavior changes to existing
tools belong there too. Do **not** add changelog entries for routine data
refreshes (re-exported source CSVs, regenerated outputs, new history rows)
or for tweaks to when an existing CI workflow runs (path filters, branch or
schedule triggers). A new CI capability (a new deploy target, mirror, or
workflow that publishes or syncs something) is a feature and does get an
entry.

## Random queries

One-off requests that are not about developing the dashboard itself (ad hoc
rankings, contact lists, outreach emails/scripts, etc.) go in
`random_queries/`, one subfolder per topic, with the script that produced the
output next to it. The folder is git-ignored (outputs often contain officer
emails), so no `CHANGELOG.md` entry is needed for anything in it.

## Required local input files (never commit these)

Four vTools exports must exist in the repo root before running
`generate_vitality_report.py`. Exact filenames and required columns are
documented in `README.md` under "Exporting the source data" — read that
before touching data-loading code, since column names are vTools's exact
export headers (including a trailing space in `"School Name "`) and are
easy to get subtly wrong:

- `Student Branch and Member Count.csv`
- `Student Branch Chapters and Affinity Group Member Count.csv`
- `Volunteer List by OU.csv`
- Any `*Events*.csv` (glob-matched, most-recently-modified wins — filename is not fixed)

The first three are vTools's native **tab-delimited, UTF-16** exports
(`encoding="utf-16"`, `delimiter="\t"`); the events file is standard
UTF-8 CSV (`encoding="utf-8-sig"`).

A fifth file, `Member Detail View.csv` (also native tab-delimited UTF-16),
is **optional** — it enables the Society Memberships trend, the
"Membership Grades (Student → Professional)" bar chart and its promotion
tracking, and the `member_society_lookup/` tool, but
`generate_vitality_report.py` runs fine without it (`count_society_memberships()`
and `count_member_grades()` just return `{}` and those trends stay empty).
It's the heaviest of the five for PII (name, email, address, phone per
member), so it's git-ignored like the required four.

All five are git-ignored (personal data: names, emails, phone numbers) —
`.gitignore` covers them by literal/glob filename. Generated outputs
derived from them (`vitality_report.csv`, `vitality_dashboard.html`,
`vitality_history.csv`, `society_membership_history.csv`,
`membership_type_history.csv`, `membership_promotions_summary.csv`,
`university_report.html`, `society_report.html`)
contain no PII and are committed; `ou_outreach/ou_outreach.csv`,
`officer_terms/officer_terms.csv`, `member_society_lookup/lookup.html`,
`membership_grade_changes.csv`, and `member_grade_snapshot.csv` **do**
contain PII (officer or member names/emails/numbers) and are git-ignored
even though they're generated.

## Architecture

### Core data model (`generate_vitality_report.py`)

Everything downstream depends on this pipeline, in order:

1. `load_ou_universe()` — reads the two member-count CSVs into `dict[spoid, OU]`. OU type comes from the **SPOID prefix** (`ou_type_for_spoid`), not the source file's own type column (unreliable — never emits "Affinity Group"): `STB`→Student Branch, `SBC`→Student Branch Chapter, `SBA`→Affinity Group.
2. `load_officers(units)` — joins `Volunteer List by OU.csv` by exact SPOID match, populating each `OU.officers` set. Position titles are passed through `normalize_position()` first, because vTools prefixes Affinity Group/SIGHT officer titles (`"Affinity Group Chair"`, `"SIGHT Advisor"`) instead of using the plain role name — without normalizing, `"Chair" in ou.officers` silently misses them.
3. `find_events_file()` + `load_events(units)` — picks the most-recently-modified `*Events*.csv`, parses each row's comma-separated `SPOID` field (an event can list multiple co-hosting OUs), and increments `events_general`/`events_technical` **only if the event is reported** (every `Reported On` entry non-empty and non-`"N/A"`) and dated in `VITALITY_YEAR` (the year read in `EVENT_TIMEZONE`, Bogotá, since vTools dates are UTC; `global/` passes `tz=timezone.utc`) and not cancelled. Unreported events go into separate `events_unreported_*` counters — tracked but never counted toward requirements. `OU.events_by_year` keeps `[reported, unreported]` for every year in the file, for the rebates.
4. `evaluate(ou)` — the single source of truth for pass/fail per OU, returning a dict (`members_met`, `events_met`, `chair_met`, `counselor_met`, `officers_status`, `requirements_met` 0-3, `overall` bool). Every consumer (CSV writer, dashboard, OU outreach, officer terms, print reports) calls this rather than re-deriving status.

Per-type thresholds live in `CRITERIA` (members/events minimums,
`technical_only` flag for Chapters). The second required officer role is
`"Counselor"` for Student Branches and `"Advisor"` for everything else
(`counselor_role()`) — the two titles never mix within a type in the
source data.

### Output generators

All consume the same `list[OU]` + `evaluate()`:

- `write_csv()` — flat CSV, one row per OU.
- `write_history(units, path)` — stores one snapshot row per OU per day in `vitality_history.csv` via `write_daily_snapshot()` (shared with the society/grade histories): rows already dated today are **replaced**, not duplicated or skipped, so a later run the same day corrects the earlier one; the file is rewritten through a `.tmp` and swapped in. Must run *before* `build_dashboard()` in `main()` so the Trends tab includes today's snapshot.
- `count_society_memberships()` + `write_society_history()` — same replace-today snapshot pattern as `write_history()`, but reads the optional `Member Detail View.csv` (Colombia Section rows only) and appends one row per IEEE Society to `society_membership_history.csv` (`{date, code, name, count}` — aggregate only, no membership numbers). No-ops silently if `Member Detail View.csv` isn't present that run, unlike the four core exports which are required.
- `count_member_grades()` + `write_grade_history()` — same pattern again, but groups by the `Grade` column, scoped to just `GRADE_TREND_KEYS` (`"Student Member"`, `"Graduate Student Member"`, `"Member"` — the student-to-professional progression; other grades like Senior Member are out of scope and not counted), appending to `membership_type_history.csv` (`{Date, Grade, Member Count}`). `load_grade_history_trend()` reads it back fixed to that same order (not sorted by count, since identity — not rank — must stay stable per the dataviz skill's categorical-color rule) — and, given the promotions summary, back-estimates a grade an older snapshot didn't capture (the next dated value minus tracked promotion inflow into it since), returning a parallel `estimated` bool mask so the dashboard can render that cell distinctly rather than as a real recorded count; a cell with no entry at all for the next date (never verified) is left as a gap instead of guessed at — but a verified-zero entry (checked, and nothing flowed in) is still used, distinct from "never checked."
- **Promotion tracking** (`load_member_directory()`, `load_grade_snapshot()`/`write_grade_snapshot()`, `detect_promotions()`, `write_promotions_log()`/`write_promotions_summary()`, `load_promotions_summary()`): `main()` loads the full per-member `{grade, first, last, email}` directory once (`load_member_directory()`) and reuses it for both `count_member_grades()` and promotion detection — no need to re-parse `Member Detail View.csv` twice. Promotion detection needs a memory of each member's *previous* grade to diff against (the "Grade History" column in the vTools export only has year-level granularity, not useful here), so `member_grade_snapshot.csv` (git-ignored, PII: member numbers) stores every Colombia Section member's grade as of the last run and is overwritten each run via `write_grade_snapshot()`. `detect_promotions()` compares that snapshot against the current directory and returns every member whose grade moved away from `PROMOTION_SOURCE_GRADES` (Student Member / Graduate Student Member); it returns `[]` on the very first run (no prior snapshot to diff against — that run only seeds the baseline). Detected promotions are logged two ways: `write_promotions_log()` appends full name/email rows (dated) to `membership_grade_changes.csv` (git-ignored, PII, local reference only — e.g. for congratulating/following up with promoted members), while `write_promotions_summary()` appends only aggregate `{Date, From Grade, To Grade, Count}` rows to `membership_promotions_summary.csv` (no PII, committed) — the latter is what `load_promotions_summary()` feeds into the dashboard's click-to-reveal promotion panel, since the public GitHub Pages dashboard must never carry member names.
- `build_dashboard()` — the big one: an f-string templating an entire self-contained HTML page. The page's CSS and JS live in `dashboard_assets/dashboard.{css,js}` with `@@NAME@@` placeholders filled by `render_asset()` and inlined into the output (the generated HTML still has no external assets). Produces `vitality_dashboard.html` with three tabs (Overview / Quick Wins / Trends — client-side JS tab switcher, no routing), university/society filters that sync to URL query params and cascade against each other (option lists narrow based on the other filter's selection, computed from a university↔society JSON map embedded at generation time), two hand-rolled inline-SVG line charts sharing one generic `renderLineChart()` (a `'percent'`-mode chart for `renderTrendChart()` reading `load_history_trend()`'s aggregation of `vitality_history.csv`, and a `'count'`-mode chart for `renderSocietyTrendChart()` reading `load_society_history_trend()`'s full aggregation of `society_membership_history.csv` behind a checkbox filter panel capped at `SOCIETY_TREND_MAX_SELECTED` (8) and defaulting to the top `SOCIETY_TREND_TOP_N` (5)), and a separate hand-rolled inline-SVG **grouped bar chart** (`renderGradeBarChart()`, its own renderer, not `renderLineChart()`) for the "Membership Grades (Student → Professional)" card, reading `load_grade_history_trend()`'s aggregation of `membership_type_history.csv` — one bar group per recorded date, one bar per `GRADE_TREND_KEYS` entry, rounded top / square baseline per the dataviz skill's bar mark spec. Each bar group is also a click target (`gradeBarPinnedIndex` state, not just hover): clicking pins a detail panel below the chart showing the promotion counts (from `gradePromotionsByDate`, aggregate-only) recorded between that date and the previous one.
- `SOCIETY_MEMBERSHIP_CODES` (in `generate_vitality_report.py`) maps vTools's per-member society codes (e.g. `"MEMPE031"`) to full names; `society_display_name()` derives the same mapping in the compact form (`"PE31"`) that `derive_society()` pulls out of OU chapter names, for the dashboard's Society filter labels. Codes not in this dict (Councils like `SEN39`/`NANO42`, Affinity Groups `WIE`/`SIGHT`) fall back to the raw code — extend the dict rather than guessing.
- `build_grouped_print_report()` — generic print-friendly report generator (group-by key + optional extra column), used by both `build_university_report()` and `build_society_report()`. Always light-themed (meant to be printed/saved as PDF), one page per group with `page-break-after: always`, and a `printOnly(id)` JS helper that scopes `window.print()` to a single group's page via a `print-single` body class + `print-target` class, triggered by clicking a name in the table of contents (the TOC itself is hidden in single-page prints). Anchors are unique, accent-folded slugs.
- **Dashboard filters and "Export current view"** (in `build_dashboard()` + `dashboard_assets/dashboard.js`): the filter bar has search, University, Society, Vitality (`status`: met / notmet / one = missing exactly one requirement / two), OU type checkboxes (`types`: branch/chapter/ag) and, only on multi-Section pages, Council → Section (cascading). Every `.ou-row` carries `data-type`/`data-req`/`data-section`/`data-council` beside the old attributes, and `rowMatches()` in dashboard.js is the single "is it in the view" test: it drives the tables, the tiles (`data-tile`, now recomputed), member counts and the Quick Wins badge; all filters sync to the URL. The export (`dashboard_assets/export_view.js`) reads the visible Overview rows **in DOM order** (so sorting by members carries into exports), maps them to the `#export-data` JSON (`export_records()`: one compact, already-`evaluate()`d record per OU incl. `missing_requirements()`), splits by the dialog's "one report per" (none/branch/section/council/society; optional nesting of Chapters/AGs under their branch by university, off by default because it overrides the on-screen order) and renders one `.group-page` per group into the off-screen `#export-pages` (light styles from `dashboard_assets/export_pages.css`, scoped to `.export-pages`, whatever the dashboard theme). PDFs come from `dashboard_assets/report_export.js`: a dependency-free PDF writer (base-14 Helvetica/WinAnsi; lays out the blocks a `.group-page` is made of: h1, `.context`/`.subtitle`/`.type-note`, `.stat-row`, `.bar-chart`, `.checklist`, h2, tables incl. `tr.family` band rows, notes; colors/bold from computed styles) plus a stored-ZIP writer; names/folders come from `data-filename`/`data-folder`. A new block type on those pages needs teaching to `renderGroupPage()` or it prints as a plain paragraph. Print adds `body.printing-export` so only `#export-pages` prints. `window.__exportView.render({group, nest})` is the hook `export_report_pdfs.py` uses. `build_dashboard(scope_label=, generated_on=)` name the whole view in exports and date them. `build_dashboard(section_links=)` (Section name to href, passed by `r9/` and `global/` for Region pages only) puts `data-href` on the Section options; `updateURLParams()` then shows the `#section-link` "Open Section dashboard" link with the other filters carried over. Tables are rendered most-members-first (`data-dir="desc"` on the Members header), and every dashboard prints "Generated at <local date time>" in the byline row.

`main()` orchestrates all of the above in the order dependencies require
(officers/events must be loaded before `evaluate()` is meaningful; history
must be written before the dashboard reads it).

- **Rebates tab** (`open_rebate_year()`, `evaluate_rebate()`, `update_rebates()`, `render_rebates()` in `build_dashboard()`): Student Branches only, separate from `evaluate()`. Rebate year Y needs 12 members at 31 Dec Y-1, 4 reported events in Y-1, Chair + Counselor, and the Y Annual Plan submitted. "Eligible" means only the 12 members; "complete" means all four (`data-rebate` on each row: complete/missing/ineligible, counted by `drawRebateStats()` in dashboard.js for the heading and charts). While open (1 Nov Y-1 to 15 Mar Y) each entry point (root, `r9/dashboards/`, `global/dashboards/`) rewrites its `rebates_<Y>.csv` (committed, no PII) and the tab always renders from that file; Members are the last count saved by 31 December and never change afterwards: from January the column is carried over, Student Branches without a stored row (created from 1 January) don't apply and are skipped, stored rows missing from a run are kept, and with no stored file nothing is written (a warning, no tab). November/December runs save members even without Annual Plan rows for Y (keeping the stored plan text); from January, no Annual Plan rows, or no open rebate, means the file is left alone. The page shows only `VITALITY_YEAR`'s file (tabs "Rebates <year>" and "Rebate Quick Wins"), so in November/December Y's file is written but not displayed. The first one is 2027 (`REBATE_FIRST_YEAR`), so 2026 pages have no rebates tabs. Rebate rows set `data-req` to requirements met minus one, so the Status filter works on them.
- **Year change** (`close_year.py`, `VITALITY_YEAR`): the script copies the published pages to `<year>/` (committed, served at `/<year>/`) and the raw exports to `archive/<year>-close/` (PII, git-ignored), and refuses an already closed year; then `VITALITY_YEAR` is bumped by hand. `past_years_html()` links the archived years from the Colombia dashboard and both pickers; `close_year.py` adds one `../` to those links in the archived copies. `events_start_year()` makes the feed download reach back a year while a rebate is open.

### Satellite scripts (`ou_outreach/`, `officer_terms/`, `member_society_lookup/`)

All are separate entry points that **import from `generate_vitality_report.py`** (via `sys.path.insert(0, str(Path(__file__).resolve().parent.parent))` since it's not a package) to reuse `load_ou_universe`, `evaluate`, `CRITERIA`, `counselor_role`, `normalize_position`, `SOCIETY_MEMBERSHIP_CODES`, etc., rather than re-implementing OU loading. Run `generate_vitality_report.py` first if the source CSVs have been re-exported, since these read the same raw files independently.

- `ou_outreach/generate_ou_outreach.py` — builds a per-OU contact list (the OU's officers and, for Chapters/Affinity Groups, the parent Student Branch's Chair/Counselor, matched by exact `School Name` since STB/SBC SPOID numbering doesn't align) for every non-compliant student OU, plus a `Missing Requirements` breakdown. Filters out volunteers with `OK to Contact != "Y"`. Output feeds a Google Apps Script (`ou_outreach_email.gs`, handed off, git-ignored here) that reads its columns by name, so keep them stable.
- `officer_terms/generate_officer_terms.py` — flags **elected** positions only (Chair/Vice Chair/Secretary/Treasurer/Webmaster — Counselor/Advisor are appointed, excluded) whose `Position End` is within `SUCCESSION_ALERT_DAYS` (90) or whose tenure since `Position Start` exceeds `TERM_LIMIT_YEARS` (2).
- `member_society_lookup/generate_member_society_lookup.py` — reads `Member Detail View.csv` and always (re)writes `member_society_lookup/lookup.html`, a self-contained local page embedding only `{membership number: Society List}` pairs (no other columns) with a paste-a-list-and-count UI; optionally also prints a CLI report if membership numbers are passed as args/`--file`. `lookup.html` embeds a per-member identifier for every member in the export, so unlike every other dashboard output it must **never** be committed or published — it's git-ignored even though (unlike the CSVs above) it contains no names/emails.

### `r9/` — Region 9 dashboards split by Section

`r9/generate_r9_vitality.py` is a fourth satellite entry point: it imports the root loaders/generators and runs them over region-wide exports in `r9/R9 Data/` (git-ignored as a whole folder). It relies on the root loaders' **optional keyword parameters** (`load_ou_universe(branch_file, chapter_file)`, `load_officers(units, volunteer_file)`, `find_events_file(base_dir)`, `load_events(units, events_path)`, and `build_dashboard(..., title=, nav_html=)`) — their defaults must keep reproducing the root Colombia output exactly. `OU.section`/`OU.council` are read from the exports' `"Section Name   "`/`"Council Name     "` columns (trailing spaces are vTools's) and are `""` for exports without them.

It loads the region once, groups OUs by `ou.section`, and writes one scope directory per Section plus `region/` under `r9/dashboards/` (each with `index.html`, `vitality_report.csv`, `vitality_history.csv`, and both printable reports, so the dashboard's relative links work unchanged; the `region/` dashboard also gets the Council/Section filters), plus a `r9/dashboards/index.html` Section picker grouped by Council. Scope is OU vitality only: `Member Detail View.csv` is never read, so the society/grade trend cards stay in their empty state and no PII snapshot/log files are produced. The R9 volunteer export is `Volunteer List by OU.csv` (the older `... with Region & Section.csv` variant has no Affinity Group officers). Region-wide volunteer exports can also list **Past** position holders; `load_officers()` skips any row whose `Volunteer Position Status` is not `Active` for that reason (a no-op on Active-only exports). The R9 volunteer preset filters on the officer's own Region, so it drops officers of R9 OUs whose membership sits in another Region; `volunteer_file()` (used by the dashboards and `generate_section_sheet.py`) therefore prefers `global/data/Volunteer List by OU.csv` when it exists and is at least as fresh as the R9 export, and `./run_all.sh` fetches it every run (no longer the R9 preset).

### `global/` — worldwide dashboards (Region → Council → Section)

`global/generate_global_vitality.py` is the same idea one level up, over the unfiltered exports in `global/data/` (git-ignored; fetched by `./run_all.sh --global`, a separate worldwide-only run that skips every Colombia and Region 9 step, since the events alone take ~5 minutes). It imports `Scope`, `build_scopes`, `write_scope`, `render_region`, `render_index_page` and `scope_stats` from `r9/generate_r9_vitality.py` rather than duplicating them, so changes to those must keep both outputs right. `OU.region` comes from the exports' `"Region Name     "` column (`""` elsewhere) and is only used here.

Output is `global/dashboards/` (committed, no PII, published at `/beta_global/`): `index.html` (picker: per Region a card, then its Councils' Section tables), `r1/`..`r10/` (one dashboard per Region, with the Council/Section filters) and `<region>/<section-slug>/` per Section. Scope slugs are paths relative to the picker (`"r9/colombia-section"`). `explore/` (`build_explore()` + `dashboard_assets/explore.html`) is the light worldwide page: compact embedded rows, drawn 100 per table at a time, styled by the inlined `dashboard.css` with the same tiles, tables and expandable details as `build_dashboard()` (keep them alike); `society_codes()` splits joint Chapters so each society finds them. Deliberately **no** full whole-world dashboard (~12,000 OUs, ~40 MB page) and **no** per-Council directories: the picker links a Council to `<region>/index.html?council=...`. PDFs, Drive upload and the SAC sheet are R9-only.

Two things differ from the scoped exports: the worldwide volunteer export lists empty seats as rows with `OU Position Status = Vacant` (still `Volunteer Position Status = Active`), which `load_officers()` skips; and events come from the unscoped Events List API (`vtools_feed_export.py --all`, `.../v8/events/list.csv`, same columns as the R9 feed), because per-region feeds only exist for some regions.

### `automations/` — fetching the source CSVs

Standalone Playwright scripts, unrelated to the `generate_vitality_report.py` import chain above (they only produce the raw CSVs it later reads) — see `automations/README.md` for setup and the full export recipe.

- `tableau_export.py` — replicates Tableau's internal VizQL session protocol (`startSession` → `bootstrapSession` → `ensure-layout-for-sheet` → apply filters/parameters → `export-crosstab-to-csvserver` → download the tempfile) against `tblanalytics.ieee.org`, reconstructed from a captured HAR. `FILTER_PRESETS` hardcodes the index-based categorical-filter clicks two dashboards need before they show data (`volunteer_positions` → `Volunteer List by OU.csv`, `members_detail` → `Member Detail View.csv`); the other two source files use the general `export`/`list-sheets` commands directly. Best-effort — breaks on a Tableau Server upgrade.
- `export_report_pdfs.py` — fetches nothing, needs no login: opens a generated dashboard (`vitality_dashboard.html`, or `index.html` per r9 scope) headless with its filter URL params (`--types`, `--status`, `--section`, ...), calls `window.__exportView.render()` with `--group`/`--nest`, and `page.pdf()`s every rendered `.group-page`, each from its own small `set_content()` document wrapped in `.export-pages` (re-laying out the whole page per PDF was ~20x slower), into git-ignored `report_pdfs/<date>/<scope>/<options>/` plus a zip; default one PDF per Student Branch; `--r9` adds every `r9/dashboards/` scope; `--sort-members` reorders the Overview rows by `data-members` (descending) in the page before rendering, since the export reads DOM order (used for the Section/Council PDFs that get uploaded to Drive). `./run_all.sh --pdfs` runs it.
- `volunteers_api_export.py` — the one non-Playwright fetcher: the all-Regions officer list (`Volunteer List by OU.csv`) through the Tableau REST API (`tableauserverclient`, personal access token from `OU_ANALYTICS_PAT_NAME`/`OU_ANALYTICS_PAT`, view `53aef8cf-…` in "Queries for Tableau API users", filtered by OU Type name). It strips the CSV's space-padded header names (the loaders read columns by exact name, and `load_officers()` treats a missing `Volunteer Position Status` as current) and exits without writing if a required column is missing. The Student Branch Summary has no per-unit API view, so `tableau_export.py` still fetches it.
- `annual_plans_export.py` — submitted Student Branch Annual Plans for the open rebate year (`open_rebate_year()`; exits without fetching when none is open), every Region in one GET of `sbr.vtools.ieee.org/tego_/plans/search.csv` after its own `sso_login()` (no saved session). The download carries officer names, emails and finances, so `reduce_plans()` keeps only SPO ID, year, status, date and signer roles, in `global/data/Annual Plans.csv`. `load_annual_plans()` (root, `r9/`, `global/`) sets `OU.annual_plan` text on Student Branches only; `evaluate()` never reads it, only the Rebates tab does. `run_all.sh` deletes the old file when the fetch fails, so stale data never reads as "Not submitted" and the tab keeps its last saved rows.
- `vtools_export.py` — simpler: drives the real vTools Events advanced-search page and captures the "Download as CSV" button's browser download, for `*Events*.csv`.
- Both need one-time interactive `login` (real browser, IEEE SSO) before `export`, saving session cookies to `storage_state.json`/`vtools_storage_state.json` next to the scripts (`STATE_FILE` is resolved relative to `Path(__file__).resolve().parent`, not the caller's cwd, specifically so this holds regardless of where the command is run from). Those files and `automations/.venv/` are git-ignored, as is the repo-root `.envrc` (SSO password and the `OU_ANALYTICS_PAT_NAME`/`OU_ANALYTICS_PAT` token; `run_all.sh` refuses it unless `chmod 600` and passes each secret only to the step that needs it) — never remove those `.gitignore` entries.

### Styling/design conventions

The dashboard follows the project's `dataviz` skill conventions throughout — reuse these rather than inventing new colors:

- Fixed 4-step status palette (`STATUS_GOOD`/`WARNING`/`SERIOUS`/`CRITICAL`) for pass/fail states, reserved — never used for chart series.
- Categorical series colors (`--series-1` through `--series-8`, the validated default palette's full 8-slot order for line/adjacent-pair charts) — 3 used for OU type, up to 8 for the filterable society trend — a different token set from the status palette, both defined as CSS custom properties on `.viz-root` with light values on `:root` and dark values duplicated under both a `prefers-color-scheme: dark` media query and a `[data-theme="dark"]` selector (so an explicit toggle always wins over OS setting).
- Print reports (`university_report.html`, `society_report.html`) and the exported report pages (`export_pages.css`) deliberately do **not** follow this dark/light system — they're hardcoded light, since they're meant to be printed.

### CI/CD

`.github/workflows/pages.yml` deploys to GitHub Pages on push to `main`
when `vitality_dashboard.html`, `university_report.html`,
`society_report.html`, or anything under `r9/dashboards/` change (or on
manual dispatch): copies `vitality_dashboard.html`→`_site/index.html`
plus the CSV/other HTML reports, and `r9/dashboards/`→`_site/beta_r9/`
(the Region 9 beta, served as-is so its relative links hold), then
`actions/upload-pages-artifact` + `actions/deploy-pages`. No build step
— the committed HTML files are deployed as-is, which is why
`r9/dashboards/` is committed (no PII in it) rather than ignored.
`global/dashboards/` is handled the same way, served under `/beta_global/`.
