# Project README: Capstone Charter

## Files

- `scenario.md` — the setup: write your own capstone scope brief and
  milestone plan, either deepening `corvus-desk` or scoping a capstone of
  your own. Read this first.
- `capstone-charter-worksheet.md` — the file you complete: the four scope
  questions (Part 1), an architecture map across Weeks 1–12 (Part 2),
  numeric milestone acceptance bars (Part 3), and a pressure test against
  your own scope (Part 4).
- `capstone-charter-solution.md` — `corvus-desk`'s own charter, filled
  out completely, as a model for the shape of a finished answer.

## The core tension this project is built around

The Core exercise's `scope_validator.py` checks whether a brief someone
else already wrote is structurally sound. This project asks the question
one step earlier: **what should your own brief actually say**, given a
real (or realistically imagined) set of users, a real pain point, and a
build budget that can't cover everything you might want to build. There's
no script that answers this — it requires making real trade-off calls and
writing them down where Sessions 13.3, 13.4, and 13.6 can hold you to
them.

## How to work through it

1. Read `scenario.md` in full.
2. Decide: deepen `corvus-desk`, or scope your own capstone.
3. Fill in every `___FILL_ME___` in `capstone-charter-worksheet.md`.
4. Compare against `capstone-charter-solution.md` — it's corvus-desk's
   full worked charter, not a fill-in-the-blank key, and the comparison
   itself is the actual learning outcome.

## Verifying the charter is actually usable

Once your worksheet is filled in, run it through the Core exercise's
`scope_validator.py` by hand (or literally, if you format it as a JSON
brief matching `scope_briefs.json`'s shape): does every field have real
content, is the out-of-scope list non-empty, and does every rubric item
in Part 3 contain an actual number? If not, Sessions 13.3, 13.4, and 13.6
will surface the gap for you — better to find it now.
