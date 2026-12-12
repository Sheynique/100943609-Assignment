"""Import: raw PLUTO 24v2 CSV -> data contract -> clean, feature-ready Queens lots.

    python -m src.etl                                   # data/raw/pluto_24v2/pluto_24v2.csv
    python -m src.etl --extra data/samples/bad_lots.csv  # also feed extra records (bad-record demo)

Writes to data/clean/:
  lots.parquet        Queens lots that pass the contract, one row per BBL (the server reads only this)
  rejects.csv         every Queens record that failed, with its source file, row and reason
  import_report.json  counts

Rerunnable: each run rebuilds the files from the sources (written to a temp file,
then swapped in), and a BBL is loaded once, so running it twice never duplicates rows.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

from src.address import normalize_street

ROOT = Path(__file__).resolve().parents[1]
PLUTO = ROOT / "data" / "raw" / "pluto_24v2" / "pluto_24v2.csv"
CLEAN = ROOT / "data" / "clean"
PLUTO_VERSION = "24v2"

RAW_COLUMNS = ["borough", "bbl", "address", "zipcode", "bldgclass", "lotarea", "bldgarea",
               "yearbuilt", "unitsres", "numfloors", "builtfar", "residfar", "version"]
NUMBERS = ["lotarea", "bldgarea", "yearbuilt", "unitsres", "numfloors", "builtfar", "residfar"]
# Clean data schema: column -> dtype. Key: bbl (unique).
SCHEMA = {"bbl": "int64", "address": "str", "address_key": "str", "zipcode": "str", "bldgclass": "str",
          **{c: "float64" for c in NUMBERS}, "version": "str"}


def read_source(path: Path) -> pd.DataFrame:
    """Raw records as text, so the contract sees exactly what the file says."""
    df = pd.read_csv(path, usecols=RAW_COLUMNS, dtype=str, keep_default_na=False, low_memory=False)
    df = df.apply(lambda s: s.str.strip())
    df.insert(0, "row", np.arange(2, len(df) + 2))   # line number in the file (header = 1)
    df.insert(0, "source", Path(path).name)
    return df


def contract(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Check every record. Returns typed values and a reason per row ('' = passes).
    Rules are checked in order; a record gets the first rule it breaks."""
    reason = pd.Series("", index=raw.index)

    def fail(mask, text):
        reason[(reason == "") & mask] = text

    bbl = pd.to_numeric(raw["bbl"], errors="coerce")
    zipcode = pd.to_numeric(raw["zipcode"], errors="coerce")
    nums = {c: pd.to_numeric(raw[c], errors="coerce") for c in NUMBERS}

    fail(~(bbl.notna() & (bbl % 1 == 0) & bbl.between(4_000_000_000, 4_999_999_999)),
         "BBL must be 10 digits starting with 4 (Queens)")
    fail(raw["address"] == "", "missing address")
    fail(~(zipcode.notna() & (zipcode % 1 == 0) & zipcode.between(10_000, 99_999)),
         "ZIP code missing or not 5 digits")
    fail(~raw["bldgclass"].str.fullmatch(r"[A-Z][0-9A-Z]").fillna(False).astype(bool), "missing building class")
    for c in NUMBERS:
        fail((raw[c] != "") & nums[c].isna(), f"{c} is not a number")
    for c in NUMBERS:
        fail(nums[c] < 0, f"{c} is negative")
    year = nums["yearbuilt"]
    fail(year.notna() & (year != 0) & ~year.between(1600, 2025), "year built must be 0 (unknown) or 1600-2025")
    fail(raw["version"] != PLUTO_VERSION, f"PLUTO version must be {PLUTO_VERSION}")
    ok = reason == ""
    duplicate = pd.Series(False, index=raw.index)
    duplicate[ok] = bbl[ok].duplicated(keep="first")   # only among records that passed
    fail(duplicate, "duplicate BBL (already loaded)")

    typed = pd.DataFrame({
        "bbl": bbl, "address": raw["address"].str.split().str.join(" ").str.upper(),
        "zipcode": zipcode, "bldgclass": raw["bldgclass"], **nums, "version": raw["version"]})
    return typed, reason


def build(sources: list[Path]) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    raw = pd.concat([read_source(p) for p in sources], ignore_index=True)
    queens = raw[raw["borough"] == "QN"]
    typed, reason = contract(queens)
    good = typed[reason == ""].copy()
    good["bbl"] = good["bbl"].astype("int64")
    good["zipcode"] = good["zipcode"].astype("int64").astype(str)
    good["address_key"] = good["address"].map(normalize_street)
    clean = good[list(SCHEMA)].astype(SCHEMA).sort_values("bbl").reset_index(drop=True)
    rejects = queens[reason != ""].assign(reason=reason[reason != ""])
    report = {"pluto_version": PLUTO_VERSION, "sources": [Path(p).name for p in sources],
              "rows_read": int(len(raw)), "not_queens": int(len(raw) - len(queens)),
              "clean_rows": int(len(clean)), "rejected_rows": int(len(rejects)),
              "rejected_by_reason": {k: int(v) for k, v in rejects["reason"].value_counts().items()}}
    return clean, rejects, report


def _replace(write, target: Path) -> None:
    tmp = target.with_name(target.name + ".tmp")
    write(tmp)
    os.replace(tmp, target)


def run_import(pluto: Path = PLUTO, out_dir: Path = CLEAN, extra: list[Path] = ()) -> dict:
    clean, rejects, report = build([Path(pluto), *map(Path, extra)])
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    _replace(lambda p: clean.to_parquet(p, index=False), out_dir / "lots.parquet")
    _replace(lambda p: rejects.to_csv(p, index=False), out_dir / "rejects.csv")
    (out_dir / "import_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pluto", type=Path, default=PLUTO)
    ap.add_argument("--extra", type=Path, nargs="*", default=[], help="more records in PLUTO columns")
    ap.add_argument("--out", type=Path, default=CLEAN)
    a = ap.parse_args()
    report = run_import(a.pluto, a.out, a.extra)
    print(json.dumps(report, indent=2))
    print(f"Clean lots -> {a.out / 'lots.parquet'} | rejects -> {a.out / 'rejects.csv'}")


if __name__ == "__main__":
    main()
