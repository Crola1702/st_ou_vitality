#!/usr/bin/env python3
"""Archive the finished VITALITY_YEAR before moving on to the next one.

    ./run_all.sh && ./run_all.sh --global   # the last exports, on 31 December
    python3 close_year.py

Copies the published pages into <year>/ (committed, served at /<year>/, laid
out like the live site) and the raw exports behind them into
archive/<year>-close/ (git-ignored: they hold personal data). Refuses to touch
a year that is already closed. Afterwards bump VITALITY_YEAR in
generate_vitality_report.py.
"""
from __future__ import annotations

import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

from generate_vitality_report import BASE_DIR, VITALITY_YEAR

# source -> name in the archived site (same layout as .github/workflows/pages.yml)
PAGES = {
    "vitality_dashboard.html": "index.html",
    "vitality_report.csv": "vitality_report.csv",
    "university_report.html": "university_report.html",
    "society_report.html": "society_report.html",
    "r9/dashboards": "beta_r9",
    "global/dashboards": "beta_global",
}
RAW_DIRS = [".", "r9/R9 Data", "global/data"]


def close_year(base: Path, year: int) -> None:
    site, raw = base / str(year), base / "archive" / f"{year}-close"
    for dest in (site, raw):
        if dest.exists():
            sys.exit(f"{dest} already exists: {year} is closed. Nothing was changed.")
    missing = [source for source in PAGES if not (base / source).exists()]
    if missing:
        sys.exit(f"Missing {', '.join(missing)}: run ./run_all.sh and ./run_all.sh --global first.")

    # Built next to the final names and renamed at the end, so a failed copy never looks closed.
    site_tmp, raw_tmp = site.with_name(f"{year}.tmp"), raw.with_name(f"{year}-close.tmp")
    for tmp in (site_tmp, raw_tmp):
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True)
    for source, name in PAGES.items():
        copy = shutil.copytree if (base / source).is_dir() else shutil.copy2
        copy(base / source, site_tmp / name)
    # The copies sit one folder deeper, so their links to earlier years need one more "../".
    for page in ("index.html", "beta_r9/index.html", "beta_global/index.html"):
        path = site_tmp / page
        text = path.read_text(encoding="utf-8")
        path.write_text(re.sub(r"Past years: .*", lambda m: m[0].replace('href="', 'href="../'), text), encoding="utf-8")
    for folder in RAW_DIRS:
        (raw_tmp / folder).mkdir(parents=True, exist_ok=True)
        for file in (base / folder).glob("*.csv"):
            shutil.copy2(file, raw_tmp / folder / file.name)
    raw_tmp.rename(raw)
    site_tmp.rename(site)

    print(f"Archived {year} into {site} and its raw exports into {raw}. Generated on:")
    for page in ("vitality_dashboard.html", "r9/dashboards/index.html", "global/dashboards/index.html"):
        print(f"  {page}: {datetime.fromtimestamp((base / page).stat().st_mtime):%Y-%m-%d %H:%M}")


if __name__ == "__main__":
    close_year(BASE_DIR, VITALITY_YEAR)
