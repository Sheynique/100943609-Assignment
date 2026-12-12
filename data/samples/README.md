# Sample records (made up)

Small files for the tests and the bad-record demo. Not real PLUTO rows, except
the Bayside lot (BBL 4073270033), copied from the A4 saved example.

- `lots_sample.csv`: good lots in PLUTO 24v2 columns, including two lots sharing
  an address in different ZIPs, two sharing an address in the same ZIP, a co-op
  (D4), a shared lot (A8) and one Manhattan lot (filtered out: not Queens).
- `bad_lots.csv`: one record per data-contract rule it breaks (bad BBL, missing
  address, 4-digit ZIP, missing class, text in a number, negative lot area,
  year 2099, wrong PLUTO version, duplicate BBL).

Demo: `python -m src.etl --extra data/samples/bad_lots.csv`, then open `data/clean/rejects.csv`.
