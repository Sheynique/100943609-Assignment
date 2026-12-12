"""Address normalising, shared by the import (PLUTO addresses) and the lookup (request addresses).

One function for both sides, so a request matches PLUTO exactly when both clean
to the same key. Supported: "<house number> <street>[, <place>][, NY][ <ZIP>]".
"""
from __future__ import annotations

import re

# Street types, written the way PLUTO 24v2 spells them. Only the LAST word is
# expanded, so "St Nicholas Avenue" keeps its "ST".
STREET_TYPES = {
    "ST": "STREET", "STR": "STREET", "AVE": "AVENUE", "AV": "AVENUE", "RD": "ROAD",
    "PL": "PLACE", "DR": "DRIVE", "LN": "LANE", "BLVD": "BOULEVARD", "CT": "COURT",
    "TER": "TERRACE", "TERR": "TERRACE", "PKWY": "PARKWAY", "CRES": "CRESCENT",
}
_ORDINAL = re.compile(r"^(\d+)(ST|ND|RD|TH)$")
_ZIP = re.compile(r"\b(\d{5})(?:-\d{4})?\b")
_TRAILING_ZIP = re.compile(r"\s+(?:NY\s+)?(\d{5})(?:-\d{4})?$")


def normalize_street(text: str) -> str:
    """'47 - 14 211th St.' -> '47-14 211 STREET'."""
    s = re.sub(r"[.#]", " ", str(text).upper())
    s = re.sub(r"(\d+)\s*-\s*(\d+)", r"\1-\2", s)
    words = [(_ORDINAL.sub(r"\1", w)) for w in s.split()]
    if len(words) > 1:
        words[-1] = STREET_TYPES.get(words[-1], words[-1])
    return " ".join(words)


def parse_address(text: str) -> tuple[str, str | None]:
    """Request address -> (street key, ZIP or None)."""
    s = " ".join(str(text).upper().split())
    if "," in s:
        street, rest = s.split(",", 1)
        found = _ZIP.search(rest)
    else:
        found = _TRAILING_ZIP.search(s)
        street = s[:found.start()] if found else s
    return normalize_street(street), (found.group(1) if found else None)


_QUEENS_NUMBER = re.compile(r"^(\d{2,3})(\d{2})(?= )")


def queens_hyphen_variant(key: str) -> str | None:
    """Queens house numbers are '<cross street>-<house>' (170-29); sales and people often
    drop the hyphen (17029). For a 4-5 digit number, give the hyphenated form; else None."""
    m = _QUEENS_NUMBER.match(key)
    return f"{m.group(1)}-{m.group(2)}{key[m.end():]}" if m else None
