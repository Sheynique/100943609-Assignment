"""The import: PLUTO CSV -> data contract -> clean Parquet + rejects with reasons."""
from pathlib import Path

import pandas as pd
import pytest

from src import etl

SAMPLES = Path(__file__).resolve().parents[1] / "data" / "samples"
GOOD, BAD = SAMPLES / "lots_sample.csv", SAMPLES / "bad_lots.csv"


@pytest.fixture
def run(tmp_path):
    def _run(extra=(BAD,)):
        report = etl.run_import(GOOD, tmp_path, extra=list(extra))
        return report, pd.read_parquet(tmp_path / "lots.parquet"), pd.read_csv(tmp_path / "rejects.csv", dtype=str)
    return _run


def test_each_bad_record_is_rejected_with_its_reason(run):
    _, clean, rejects = run()
    reasons = dict(zip(rejects["address"].fillna(""), rejects["reason"]))
    assert reasons == {
        "1-01 BAD BBL STREET": "BBL must be 10 digits starting with 4 (Queens)",
        "": "missing address",
        "1-02 SHORT ZIP STREET": "ZIP code missing or not 5 digits",
        "1-03 NO CLASS STREET": "missing building class",
        "1-04 TEXT AREA STREET": "bldgarea is not a number",
        "1-05 NEGATIVE LOT STREET": "lotarea is negative",
        "1-06 FUTURE STREET": "year built must be 0 (unknown) or 1600-2025",
        "1-07 OLD RELEASE STREET": "PLUTO version must be 24v2",
        "47-14 211 STREET": "duplicate BBL (already loaded)",
    }
    assert rejects["source"].str.endswith("bad_lots.csv").all()
    assert not clean["bbl"].isin([40732700, 4099990001, 4099990005]).any()


def test_bad_records_never_change_the_clean_data(run):
    _, with_bad, _ = run()
    _, without_bad, _ = run(extra=())
    pd.testing.assert_frame_equal(with_bad, without_bad)
    bayside = with_bad.set_index("bbl").loc[4073270033]
    assert bayside["lotarea"] == 3248.0          # the duplicate's 9999 never got in


def test_clean_data_follows_the_schema(run):
    _, clean, _ = run()
    assert {c: str(t) for c, t in clean.dtypes.items()} == etl.SCHEMA
    assert clean["bbl"].is_unique
    row = clean.set_index("bbl").loc[4050010001]
    assert row["address_key"] == "32-41 76 STREET"   # PLUTO's "ST" cleaned like a request
    assert row["zipcode"] == "11370"
    assert row["yearbuilt"] == 0.0                   # 0 = unknown is allowed


def test_only_queens_lots_are_loaded(run):
    report, clean, _ = run()
    assert (clean["bbl"] // 1_000_000_000 == 4).all()
    assert report["not_queens"] == 1
    assert report["clean_rows"] == 8 and report["rejected_rows"] == 9


def test_rerun_does_not_duplicate_rows(run):
    _, first, _ = run()
    report, second, rejects = run()
    pd.testing.assert_frame_equal(first, second)
    assert len(rejects) == 9 and report["clean_rows"] == len(second)
