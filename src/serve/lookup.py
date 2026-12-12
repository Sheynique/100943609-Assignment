"""Find the lot for a request address in the imported data (data/clean/lots.parquet)."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.address import parse_address, queens_hyphen_variant


class LotStore:
    """The clean Queens lots, loaded once and indexed by normalised address."""

    def __init__(self, parquet: Path):
        self.lots = pd.read_parquet(parquet)
        self._by_key = self.lots.groupby("address_key").indices

    def find(self, address: str, bbl: int | None = None) -> list[dict]:
        """Every lot matching the address (and its ZIP / bbl, when given): 0, 1 or several."""
        key, zipcode = parse_address(address)
        if key not in self._by_key:                      # as written first; then '17029' as '170-29'
            key = queens_hyphen_variant(key) or key
        rows = self.lots.iloc[self._by_key.get(key, [])]
        if zipcode:
            rows = rows[rows["zipcode"] == zipcode]
        if bbl is not None:
            rows = rows[rows["bbl"] == int(bbl)]
        return rows.to_dict("records")
