# Scenario: A Full Mock System-Design Interview

You've been given a realistic AI Architect system-design prompt, cold —
the way it would actually arrive in an interview, with no scaffolding
beyond the prompt itself. **Your job is to work the full five-step
structure from this session's lesson, in writing, then compare against a
worked reference answer.**

## The prompt

> "A logistics company wants to add an AI assistant to their driver
> mobile app: drivers can ask natural-language questions about a
> delivery route (traffic, customer notes, package details) and get an
> answer sourced from their internal systems. They have 3,000 active
> drivers, want sub-2-second response times, and have a 3-person
> platform team with 8 weeks to get a first version live. Design the
> system."

## What's actually at stake

- **This is a cold prompt** — unlike corvus-desk, which you scoped
  yourself across Session 13.1–13.4, this one wasn't designed by you and
  doesn't automatically fit a template you already have memorized. That
  gap is deliberate: a real interview prompt is never exactly your own
  capstone.
- **The five-step structure is what makes an unfamiliar prompt
  tractable.** Without it, an unfamiliar domain (logistics, driver
  mobile apps) can feel like it requires new knowledge; with it, you'll
  find most of the actual design decisions map directly onto material
  this program already covered — a RAG-and-tool-use shape again, just
  with different requirements and constraints.
- **8 weeks and 3 people is a real constraint**, not a throwaway detail
  — it should visibly shape your Part 5 ("cut") decisions, the same way
  corvus-desk's own scope brief was shaped by its build-day budget.

## What the Core exercise doesn't cover

The Core exercise's `answer_scorer.py` checks whether a written answer
has the *shape* of a strong answer (a number, a trade-off, a failure
mode). This project asks you to actually produce a full answer, cold,
using the five-step structure end to end — the exercise checks a
symptom of quality; this project produces the real thing.

## Core path vs. Pro path in this session

The Core-path takeaway: given a set of written answers, `score_answers`
correctly flags missing numbers, trade-offs, and failure modes. The
Pro-path judgment: producing a full, structured system-design answer to
an unfamiliar prompt, under a real constraint, with specificity at every
step — has no script that answers it.
