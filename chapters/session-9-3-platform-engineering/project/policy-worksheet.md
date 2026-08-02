# Roadmap Worksheet: Extending the Golden Path for AI Teams

Fill in every `___FILL_ME___` below with your own reasoning. Compare
against `policy-solution.md` once you've made a genuine attempt.

## Part 1 — Sequence the backlog

You do not have budget for all 16 engineer-weeks up front. Put the five
`capability_backlog.json` items in the order you'd actually build them,
and justify each position — not just "high impact first," but reasoning
about dependencies between items (does one item ship a capability that's
useless without another?) and about what "shippable and adoptable" means
at each step, not just "shippable."

| Order | Capability | Why here, not earlier or later |
|---|---|---|
| 1 | ___FILL_ME___ | ___FILL_ME___ |
| 2 | ___FILL_ME___ | ___FILL_ME___ |
| 3 | ___FILL_ME___ | ___FILL_ME___ |
| 4 | ___FILL_ME___ | ___FILL_ME___ |
| 5 | ___FILL_ME___ | ___FILL_ME___ |

## Part 2 — Where does `batch-job-self-service-onboarding` fit?

`batch-job` is a different finding than `model-serving` — an
`ADOPTION_PROBLEM`, not a `CAPABILITY_GAP` — and it's cheap (2 weeks).
Answer in a few sentences:

1. Does fixing `batch-job` belong in the same roadmap as the
   model-serving work, or is it a distraction from the actual priority?
   ___FILL_ME___
2. If a capability gap and an adoption problem both show up in the same
   report, should they generally compete for the same roadmap slots, or
   are they different kinds of work a platform team can — and maybe
   should — do in parallel? ___FILL_ME___

## Part 3 — Define what "it worked" actually means

The lesson's worked scenario describes a platform team that shipped a
well-designed capability and declared success based on a dashboard number
that didn't measure what mattered ("78% of internal services on the
golden path," while quietly missing that it was ~0% of the audience that
mattered for this specific initiative). Design metrics that would have
caught that mistake earlier this time.

1. What's the single most important number to track after
   `gpu-node-pool-scheduling`, `model-artifact-mounting`, and
   `warmup-aware-health-check` all ship? Be specific — not "adoption," but
   adoption *of what, measured how, and by when*. ___FILL_ME___
2. Six months after shipping, the model-serving adoption number is still
   low — say, 15%, up from 0% but far from the 90%+ `web` achieves. What
   are at least two different explanations that number could hide, and
   what would you check to tell them apart? (Hint: re-read the Core
   exercise's distinction between a capability gap and an adoption
   problem — a shipped capability can still have an adoption problem of
   its own.) ___FILL_ME___
3. What's a *vanity metric* this initiative could easily produce that
   would look like success without actually being one? ___FILL_ME___

## Part 4 — The hard trade-off

Say `gpu-node-pool-scheduling` slips from an estimated 6 weeks to a real
10, and leadership asks whether to ship `model-artifact-mounting` and
`warmup-aware-health-check` first "to show progress" even though neither
one lets a single model-serving team actually deploy without GPU
scheduling already in place. Using this scenario's own dependency
structure, explain in a few sentences why shipping visible-but-unusable
capabilities to "show progress" would be a mistake here — and what
"showing progress" should look like instead while the real blocker is
still in flight. ___FILL_ME___
