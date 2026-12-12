# Project brief — serving the Queens above-median model (A5)

Living brief. Keep it short; link to the owner of each decision.

## Intent

Extend the Assignment 2 FastAPI app (`Main.py`) with `POST /predict`: a **listing agent** sends the address
of a 1–3 family house in Queens and a proposed 2025 sale date, and gets the
probability that it sells **above the median** of its comparison sales, a
yes/no class, and the reasons (see [`A5.md`](A5.md) Part 1).

## Where it came from

- A3 (harness, framing, research) and A4 (pipeline, experiments, chosen model) live in
  [Sheynique/Assng3-4-AIDI-1100-100943609](https://github.com/Sheynique/Assng3-4-AIDI-1100-100943609).
- Copied into this A2 repo from there at commit `4e363b6`: `src/features.py`, `src/model.py`, `src/drift.py`,
  `artifacts/` (model, metadata, example), `GLOSSARY.md`, ADR 0001, the skills and the stage 04 contract.
  `src/model.py` must keep its module path: `artifacts/model.joblib` refers to its classes.

## Status

| Stage | Assignment | Check | Notes |
|---|---|---|---|
| 04 Serve | A5 | pass (script) | 80 tests pass incl. feature parity; /predict served from Docker. Decisions: A2 app extended, A4 model unchanged, Parquet, model + data copied into the image. |

## Open questions

- None.
