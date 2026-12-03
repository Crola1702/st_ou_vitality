"""Cut the unfiltered Student Branch Summary exports down to one Section or Region.

The view's own Section/Region filters can only be set by index into Tableau's
value list, and that order shifts (Region index 8 silently became R8 instead
of R9). run_all.sh therefore exports the view unfiltered and this keeps only
the rows whose COLUMN (header compared without vTools's trailing spaces)
equals VALUE, for both member-count files, written back in vTools's
tab-delimited UTF-16 format so every consumer reads them as before.

Usage: python3 automations/scope_branch_summary.py SRC_DIR COLUMN VALUE DST_DIR
  e.g. ... global/data "Section Name" "Colombia Section" .
"""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from generate_vitality_report import read_vtools_tsv  # noqa: E402

FILES = ("Student Branch and Member Count.csv",
         "Student Branch Chapters and Affinity Group Member Count.csv")


def scope_rows(rows, column: str, value: str):
    for row in rows:
        if next((v for k, v in row.items() if k and k.strip() == column), "").strip() == value:
            yield row


def scope_file(src: Path, dst: Path, column: str, value: str) -> None:
    rows = read_vtools_tsv(src)
    first = next(rows)
    kept = list(scope_rows([first, *rows], column, value))
    # An empty cut (typo, renamed column/value) would otherwise wipe every OU.
    if not kept:
        sys.exit(f"0 rows with {column} = {value!r} in {src}; not overwriting {dst}")
    with open(dst, "w", encoding="utf-16", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(first), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(kept)
    print(f"Wrote {len(kept)} rows with {column} = {value!r} to {dst}")


def main(src_dir: Path, column: str, value: str, dst_dir: Path) -> None:
    for name in FILES:
        scope_file(src_dir / name, dst_dir / name, column, value)


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), sys.argv[2], sys.argv[3], Path(sys.argv[4]))
