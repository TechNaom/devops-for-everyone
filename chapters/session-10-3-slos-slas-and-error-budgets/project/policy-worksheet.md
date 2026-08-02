# Policy Worksheet: SLIs, SLOs &amp; an Error-Budget Policy for `docs-assistant`

Fill in every `___FILL_ME___` below with your own reasoning. Compare
against `policy-solution.md` once you've made a genuine attempt.

## Part 1 — Design the SLI/SLO set

`docs-assistant` currently has the two SLOs described in `scenario.md`:
availability (99.9%, 30-day window) and groundedness (97%, 30-day window).

1. **Is groundedness the only quality-based SLI `docs-assistant` needs, or
   is there a second failure mode a groundedness check alone wouldn't
   catch?** ___FILL_ME___ (Hint: a response can be perfectly grounded in
   the retrieved documentation and still be a real reliability failure for
   a different reason entirely — think about what "safe" means for a
   support chatbot that customers of all kinds interact with.)
2. **Propose a second quality-based SLI**, stated the way this chapter's
   SLIs are stated (a ratio, computed from something you could actually
   instrument): ___FILL_ME___. Propose a target percentage and justify why
   you picked that number rather than a stricter or looser one:
   ___FILL_ME___.
3. **Should the groundedness SLO's window be the same 30 days as
   availability, or does quality drift deserve a different measurement
   window?** ___FILL_ME___ Justify your answer using how quickly each kind
   of problem is usually noticed and fixed.

## Part 2 — Error-budget policy thresholds and consequences

Design a written policy for `docs-assistant` that a real on-call engineer
or release manager could follow without further judgment calls, covering:

1. **What should happen at each budget-remaining tier** — you can reuse
   `error_budget.py`'s three tiers (`BUDGET_OK` / `BUDGET_LOW` /
   `BUDGET_EXHAUSTED`) or design your own, but state the actual
   consequence at each tier, specifically: ___FILL_ME___.
2. **What happens when `docs-assistant`'s two (or three, if you added a
   second quality SLI) SLIs are in different budget states in the same
   month** — this scenario's actual situation: availability is
   `BUDGET_LOW` (42.1% remaining) while groundedness is `BUDGET_EXHAUSTED`
   (9.7% remaining). Does the team's overall release policy follow the
   worse of the two states, the better of the two, or something else?
   Justify your choice: ___FILL_ME___.
3. **What's the green-light half of this policy** — under what specific,
   stated condition does `docs-assistant` earn permission to ship *faster*
   or take on *more* risk, not just less? ___FILL_ME___.

## Part 3 — Given this month's actual incident history, what happens now?

Using the real numbers from `scenario.md` (availability: 18.2 of 43.2
minutes remaining, 42.1%; groundedness: 126 of 1,296 minutes remaining,
9.7%):

1. **What is the concrete, specific action `docs-assistant`'s team should
   take this week**, given both numbers together? ___FILL_ME___.
2. **A product manager wants to ship a UI change that makes
   `docs-assistant`'s chat widget more prominent on the page — more
   traffic, no change to the model or retrieval pipeline at all.** Should
   this ship this month, given the current budget state? Justify your
   answer using which SLI(s) this specific change could plausibly affect:
   ___FILL_ME___.
3. **A separate team proposes an emergency prompt-template fix for the
   Aug 21-22 regression (INC-Q2)** — itself a real, if small, additional
   risk, since any prompt change could regress something else. Should this
   ship despite the groundedness budget already being in
   `BUDGET_EXHAUSTED` territory? Justify your answer, and contrast it with
   how Session 8.1's model-release-gate project handled an urgent
   safety-motivated regression: ___FILL_ME___.
