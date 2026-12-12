# Data

Raw files go in `data/raw/` and are never committed.

| File | Source | Put it at |
|---|---|---|
| PLUTO 24v2 (CSV) | NYC Planning, BYTES of the BIG APPLE archive, `nyc_pluto_24v2_csv.zip` | unzip to `data/raw/pluto_24v2/pluto_24v2.csv` |

No sales files are needed in A5: no feature or lookup uses them.
The import writes the clean, feature-ready lots to `data/clean/` (also not committed).
`data/samples/` holds small made-up records for the bad-record demo and tests.
