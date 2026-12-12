# Queens above-median sale model, A5 (serving) — agent entry file

This repo is the Assignment 2 FastAPI app (`Main.py`), extended in Assignment 5 into a FastAPI service that takes an address and a
proposed sale date, builds the A4 features from imported PLUTO data, and returns
the A4 model's answer. A3 and A4 live in
[Sheynique/Assng3-4-AIDI-1100-100943609](https://github.com/Sheynique/Assng3-4-AIDI-1100-100943609).

Current human instructions beat anything written here.

## Start here (read at most these, in order)

1. This file.
2. [`PROJECT.md`](PROJECT.md): intent, where the A4 pieces came from, status.
3. [`stages/04_serve/CONTEXT.md`](stages/04_serve/CONTEXT.md): the stage contract.
4. [`A5.md`](A5.md) Part 1: the spec the code must follow.

Use [`GLOSSARY.md`](GLOSSARY.md) words exactly. If a term is vague or missing,
run the `domain-modeling` skill before going on. If `HANDOFF.md` exists, read it first.

**Setup** (once, from the repo root): `python -m pip install -r requirements.txt`.
Raw data goes in `data/raw/` as described in [`data/README.md`](data/README.md).

**Learn (after any failed check):** fix the cause in the file that owns it (the
stage contract, a skill, `GLOSSARY.md` or this file) and add one dated line
under "Lessons" in that file.

## Skills (in `.claude/skills/`; other agents read the SKILL.md directly)

| Skill | Use it when |
|---|---|
| `grill-with-docs` | Open decisions: interview the human, write decisions down as you go. |
| `domain-modeling` | A term is vague, new, or used two ways. Updates `GLOSSARY.md` and `docs/adr/`. |
| `in-your-own-words` | Before building anything: restate the goal so the human can correct you. |
| `human-call` | Before pausing to ask: act, investigate, or ask? Only stop for real decisions. |
| `check-the-number` | Before reporting any number (probability, counts, rejects). |
| `bro` | The human asks for it plainer: restate your last message without jargon. |
| `handoff` | The chat is long or ending: write `HANDOFF.md` so a fresh session can continue. |

## Working style (Sheynique's preferences, set 2026-12-03)

- **Setup:** Windows 11, PowerShell, VS Code, Python 3 (Anaconda), Docker Desktop.
  Give commands in PowerShell; use `pathlib`, never hard-coded `/` paths.
- **Plans:** short, 3–7 bullets. Detail only when I ask for it.
- **Ask first:** show the plan and **wait for my OK before writing code or
  changing data files**. Docs and notes (`A5.md`, `GLOSSARY.md`, `PROJECT.md`)
  can be edited directly; tell me what changed.
- **Testing: test-first everywhere.** Write a failing `pytest` test, then the
  smallest code that passes it (red → green). Tests use small made-up data in
  `tests/` or `data/samples/`, never `data/raw/`. Run `python -m pytest -q` from
  the repo root; all must pass before a commit.
- **Explaining:** plain words, no jargon; one recommendation with its reason.
- Every number written into `A5.md` must come from a script or test in this repo.

## Always

- Never put raw or imported data in git (`data/raw/`, `data/clean/` are git-ignored).
- Never retrain or edit `artifacts/`: they are the A4 hand-off.
- Features are built only by `src/features.py`; never write a second version.
- The server reads only the imported data and `artifacts/`, never `data/raw/`.
- Academic integrity: the human makes the calls. Draft, recommend, and mark
  anything the human has not confirmed as `DRAFT`.
