# Solution Reference: Session 1.6 — Week 1 Lab

This isn't a single "correct" repo to diff against — a repository configuration doesn't have
one right answer the way a function does. What's here instead is a fully worked reference for
the parts of this lab that can't be verified by running a test suite: a real filled-in
postmortem (Task 3/5) and a completed branching-strategy doc (Task 4) with no placeholders
left in it, plus the fixed version of the Task 6 debug exercise.

## Files

- **`branching-strategy.md`** — the reference document from the exercise scaffold, but with
  every bracketed placeholder replaced with a concrete, realistic policy, as if for a real
  five-person team's repo.
- **`postmortem-example-filled.md`** — `POSTMORTEM_TEMPLATE.md` filled in end to end for a
  realistic (fictional) incident: a checkout-service outage caused by a missing timeout on a
  downstream call, with every section answered at the level of specificity this session asks
  for — a real timeline, a real Flow/Feedback/Continual-Learning breakdown, and three checkable
  follow-up items.
- **`ci-fixed.yml`** — the Task 6 debug exercise's workflow, with the bug fixed: the `Lint`
  step's `|| true` removed, so a genuine `flake8` failure now actually fails the job (and
  therefore actually blocks a branch-protected merge, since it's wired in as the required
  status check).

## What "done well" looks like here, concretely

Compare your own filled-in postmortem against `postmortem-example-filled.md` and check for
these specific things, not just overall similarity:

- Does your Section 2 (immediate trigger) describe a mechanical fact, with no explanation of
  *why the system allowed it* leaking in yet (that belongs in Section 4–6)?
- Does each of your Flow / Feedback / Continual Learning sections name something concrete —
  a specific missing gate, a specific signal that didn't exist, a specific past incident — 
  rather than restating the definition of the Way itself?
- Are all three of your follow-up items checkable by someone else, weeks later, with no
  ambiguity about whether they were done?

And for your own `branching-strategy.md`: does it state your repo's *actual* configured
numbers (review count, exact required check name) rather than generic language like "requires
review" with no specifics? A new contributor reading it should be able to open their first PR
without asking anyone a single clarifying question.
