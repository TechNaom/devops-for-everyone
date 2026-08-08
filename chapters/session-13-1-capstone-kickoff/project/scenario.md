# Scenario: Write Your Own Capstone Scope Brief

This session's lesson walked through `corvus-desk` — the worked example
this whole week's capstone thread uses — and the `wave-9` cohort's
scoping failure. This project asks you to do the thing itself: **write a
real scope brief and milestone plan for the capstone you are actually
going to build in Sessions 13.3, 13.4, and 13.6.**

You have two options, and either is a legitimate way to work through this
project:

1. **Build `corvus-desk` itself**, following the brief in the lesson —
   in which case this project is about deepening that brief: writing the
   milestone-by-milestone acceptance criteria in your own words, and
   defending your own in/out-of-scope calls where the lesson's brief left
   room for judgment (e.g. exactly which internal docs corpus to use,
   exactly which account-status fields the tool call returns).
2. **Scope your own AI-platform capstone**, using `corvus-desk`'s brief
   purely as a structural template — same four questions (who, what,
   done, out of scope), same four-milestone shape (M1 core service, M2
   extended capability, M3 observability/security/FinOps, M4 MLOps
   lifecycle + demo), applied to a project of your own choosing.

## What's actually at stake

- **A vague idea is not a scope brief.** "I want to build something with
  RAG" is a category, the same way "build an AI platform" was in the
  lesson. This project forces the same four questions onto whatever you
  choose to build.
- **The wave-9 failure is a real risk for any capstone**, not just a
  cautionary tale about someone else. The discipline this project asks
  for — naming an explicit cut list, writing numeric acceptance bars
  before you build, choosing one path over five — is the actual
  difference between finishing and not finishing.
- **Whatever you scope here is what Sessions 13.3, 13.4, and 13.6 will
  hold you to.** Milestone acceptance criteria you write vaguely now will
  be vague again in three weeks, when you're trying to check whether
  you're actually done.

## What the Core exercise doesn't cover

The Core exercise's `scope_validator.py` checks whether a brief someone
else already wrote is well-formed — missing fields, an empty cut list, a
non-checkable rubric. This project is the step before that: **writing
your own brief in the first place**, including the judgment calls a
validator script can't make for you — which cuts are the right cuts,
which acceptance numbers are actually meaningful for what you're
building, and which of the four milestones needs to be reshaped for a
capstone that isn't `corvus-desk`.

## Core path vs. Pro path in this session

The Core-path takeaway: given someone else's scope brief, `audit_briefs`
correctly flags structural problems — missing fields, no cut list,
unchecka­ble rubric items. The Pro-path judgment: writing a *good* brief
in the first place, one that would pass your own validator and also
holds up when a teammate (or an interviewer, per Session 13.5) asks "why
did you cut that, and why is this acceptance number the right one?" —
has no script that answers it. It requires making real trade-off calls
and writing them down where you can be held to them.
