"""Address normalising: the same function cleans PLUTO addresses (import) and request addresses (lookup)."""
import pytest

from src.address import normalize_street, parse_address, queens_hyphen_variant


@pytest.mark.parametrize("raw, key", [
    ("47-14 211 STREET", "47-14 211 STREET"),            # PLUTO form stays as is
    ("47-14 211th St", "47-14 211 STREET"),              # ordinal + abbreviation
    ("  47 - 14   211TH   street. ", "47-14 211 STREET"),  # spaces, hyphen spacing, period
    ("101-18 102nd Ave", "101-18 102 AVENUE"),
    ("1-22 Beach 91st St", "1-22 BEACH 91 STREET"),
    ("85-35 Edgerton Blvd", "85-35 EDGERTON BOULEVARD"),
    ("81-11 Utopia Pkwy", "81-11 UTOPIA PARKWAY"),
    ("20-11 St Nicholas Ave", "20-11 ST NICHOLAS AVENUE"),  # only the last word is a street type
])
def test_normalize_street(raw, key):
    assert normalize_street(raw) == key


@pytest.mark.parametrize("raw, key, zipcode", [
    ("47-14 211 Street, Bayside, NY 11361", "47-14 211 STREET", "11361"),
    ("47-14 211 Street, NY 11361", "47-14 211 STREET", "11361"),
    ("47-14 211 Street 11361", "47-14 211 STREET", "11361"),
    ("47-14 211 Street, Queens, NY 11361-1234", "47-14 211 STREET", "11361"),
    ("101-18 102 Street", "101-18 102 STREET", None),
    ("47-14 211 Street, Bayside", "47-14 211 STREET", None),
])
def test_parse_address_splits_street_and_zip(raw, key, zipcode):
    assert parse_address(raw) == (key, zipcode)


def test_empty_address_gives_an_empty_key():
    assert parse_address("   ,  NY") == ("", None)


@pytest.mark.parametrize("key, variant", [
    ("17029 93 AVENUE", "170-29 93 AVENUE"),   # Queens numbers: block part, hyphen, 2-digit house part
    ("8022 255 STREET", "80-22 255 STREET"),
    ("4714 211 STREET", "47-14 211 STREET"),
    ("47-14 211 STREET", None),                 # already hyphenated
    ("100 RIVERSIDE WALK", None),               # 3 digits: an ordinary house number
    ("123456 MAIN STREET", None),               # 6 digits: not a Queens number
])
def test_queens_hyphen_variant(key, variant):
    assert queens_hyphen_variant(key) == variant
