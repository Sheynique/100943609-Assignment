# 04 Serve — answer an address and a date (A5)

One job: a service that takes an address and a date, builds features the same
way as training, and returns the probability, the class and the reasons.

## Inputs

- Working: `A5.md` Part 1 (the spec), `PROJECT.md`.
- Reference: `src/features.py`, `src/model.py`, `artifacts/` (A4 hand-off), `data/clean/` (after the import).
- Raw: `data/raw/pluto_24v2/pluto_24v2.csv`, read **only** by the import.
- Do NOT load: the A3–A4 repo's experiments or notebooks; do not retrain.

## Process

1. Import (ETL): PLUTO → data contract → clean Parquet + rejects with reasons; rerunnable.
2. Lookup: normalised address → one lot / no lot / several lots, from the clean data.
3. Features and prediction: `in_scope` + `build_features` (A4 module) → saved model + metadata.
4. API (FastAPI): `POST /predict` with the responses and errors in `A5.md` Part 1; Dockerfile.
5. Tests: feature parity for the A4 example, the endpoint examples, the data contract.

## Outputs

- `src/etl.py`, `src/serve/`, `tests/`, `Dockerfile`, `A5.md`, `stages/04_serve/output/check.md`.

## Check (one, by script)

`python -m pytest -q` passes, including the training–serving feature parity
test. Write `pass` or `fail: <why>` to `stages/04_serve/output/check.md`.
