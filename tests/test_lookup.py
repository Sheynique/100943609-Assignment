"""Lookup: request address -> one lot, no lot, or several lots, from the imported data only."""
from pathlib import Path

import pytest

from src import etl
from src.serve.lookup import LotStore

SAMPLES = Path(__file__).resolve().parents[1] / "data" / "samples"


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    out = tmp_path_factory.mktemp("clean")
    etl.run_import(SAMPLES / "lots_sample.csv", out)
    return LotStore(out / "lots.parquet")


def bbls(lots):
    return sorted(int(l["bbl"]) for l in lots)


@pytest.mark.parametrize("address, bbl, expected", [
    ("47-14 211th St, Bayside, NY 11361", None, [4073270033]),
    ("47-14 211 STREET", None, [4073270033]),
    ("101-18 102 Street", None, [4019390001, 4094190001]),          # same address, two ZIPs
    ("101-18 102 Street, Ozone Park, NY 11416", None, [4094190001]),  # ZIP picks one
    ("10-31 McBride St, NY 11691", None, [4157140001, 4157140002]),   # same address, same ZIP
    ("10-31 McBride St, NY 11691", 4157140002, [4157140002]),         # bbl picks one
    ("4714 211th St, Bayside, NY 11361", None, [4073270033]),         # no hyphen: tried as 47-14
    ("10118 102 Street", None, [4019390001, 4094190001]),             # no hyphen, still ambiguous
    ("32-41 76 St, NY 11370", None, [4050010001]),
    ("1 Nowhere Street, NY 11361", None, []),
    ("47-14 211 Street, NY 11354", None, []),                         # right street, wrong ZIP
    ("1 Broadway, NY 10004", None, []),                               # Manhattan never imported
])
def test_find(store, address, bbl, expected):
    assert bbls(store.find(address, bbl=bbl)) == expected


def test_a_found_lot_has_the_pluto_fields_the_features_need(store):
    (lot,) = store.find("47-14 211 Street, NY 11361")
    assert lot["zipcode"] == "11361" and lot["bldgclass"] == "A1" and lot["lotarea"] == 3248.0
