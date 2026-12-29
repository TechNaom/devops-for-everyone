# Worksheet: Eval Infrastructure for All of north-relay

Fill in every `___FILL_ME___` with your own reasoning. Compare with `rollout-solution.md` after a real attempt.

## Part 1 — What kind of gap is it?

Use `eval-coverage-baseline.json`. The kinds are: *fine*, *failing*, *old*, *missing*, *missing but in the grace period*.

| Feature | Kind of gap | What has to be repaired: the feature, the test, or nothing? |
|---|---|---|
| short-reply-drafting | ___FILL_ME___ | ___FILL_ME___ |
| subject-line-suggestions | ___FILL_ME___ | ___FILL_ME___ |
| ticket-triage | ___FILL_ME___ | ___FILL_ME___ |
| thread-summarization | ___FILL_ME___ | ___FILL_ME___ |
| long-form-sequence-drafting | ___FILL_ME___ | ___FILL_ME___ |
| multi-language-drafting | ___FILL_ME___ | ___FILL_ME___ |
| sentiment-escalation-routing | ___FILL_ME___ | ___FILL_ME___ |
| meeting-notes-extraction | ___FILL_ME___ | ___FILL_ME___ |

## Part 2 — The three new golden sets

1. First: ___FILL_ME___, because ___FILL_ME___
2. Second: ___FILL_ME___, because ___FILL_ME___
3. Third: ___FILL_ME___, because ___FILL_ME___
4. Which feature stays without one, and what protects it until then? ___FILL_ME___
5. Where do the examples come from, and who decides what a good answer is? ___FILL_ME___

## Part 3 — Keeping them fresh

1. Which three existing sets get refreshed this quarter, and by which date? ___FILL_ME___
2. What does a refresh mean: throw all examples away, or something else? ___FILL_ME___
3. Who owns a golden set, and what happens on the day it gets too old? ___FILL_ME___

## Part 4 — People and machines

1. How do you spend the 10 hours of human review a week? Give a number of examples for each feature: ___FILL_ME___
2. For which features is automatic scoring enough, and why? ___FILL_ME___
3. How do you check that the automatic judge agrees with your people? ___FILL_ME___

## Part 5 — The first four weeks

1. How does the gate stay on without stopping every release? ___FILL_ME___
2. Who may allow an exception, for how long, and where is it written down? ___FILL_ME___
3. Write one rule that would have caught the long-form incident on the day the feature shipped: ___FILL_ME___
