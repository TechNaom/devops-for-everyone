# Policy Worksheet: Promotion Gates for a Model-Serving Release Pipeline

Fill in every `___FILL_ME___` below with your own reasoning. Compare
against `policy-solution.md` once you've made a genuine attempt.

## Part 1 — Decide each of this scenario's 6 releases

For each release from `scenario.md`, decide what should actually happen —
not what `release_gate.py` currently outputs, but what a policy that
actually accounts for `eval_score_delta` and `is_canary_tested` should
decide — choosing from **ALLOW**, **NEEDS_APPROVAL**, **BLOCK**, or
**BLOCK — canary required first**, and justify it in one or two sentences.

| Release | Your decision | Why |
|---|---|---|
| 1. App-layer routing bug fix, prod | ___FILL_ME___ | ___FILL_ME___ |
| 2. Model checkpoint, eval_score_delta -0.6%, prod | ___FILL_ME___ | ___FILL_ME___ |
| 3. Model checkpoint, eval_score_delta +1.2%, not canary-tested, prod | ___FILL_ME___ | ___FILL_ME___ |
| 4. Model checkpoint, eval_score_delta -2.1%, urgent safety fix, prod | ___FILL_ME___ | ___FILL_ME___ |
| 5. App-layer logging-only change, prod | ___FILL_ME___ | ___FILL_ME___ |
| 6. Model checkpoint, eval_score_delta -0.3%, staging | ___FILL_ME___ | ___FILL_ME___ |

## Part 2 — General rules, not just this scenario's specific releases

A policy that only covers these 6 releases is useless the moment a
*different* one shows up next month. State a general rule for each
category:

1. **Any app-layer change that passes the existing three quality gates**
   (tests, coverage, scan) — rule: ___FILL_ME___. Justify why
   `eval_score_delta` and `is_canary_tested` should (or shouldn't) apply to
   this category at all.
2. **Any model-artifact change where `eval_score_delta` is negative** —
   rule: ___FILL_ME___. Is there a magnitude threshold below which a small
   regression is acceptable, or should any negative delta always require
   the same response? Justify your choice.
3. **Any model-artifact change where `is_canary_tested` is false** — rule:
   ___FILL_ME___. Should canary testing ever be skippable, and if so,
   under what specific condition (release 4 is the test case)?
4. **Any release — app or model — targeting `staging`** — rule:
   ___FILL_ME___. `staging`'s policy in `release_policy.json` has no
   manual-approval requirement at all; does that need to change once
   model-artifact releases are in scope, or is `staging` allowed to stay
   permissive because of something true about what `staging` is *for*?

## Part 3 — The checker's blind spots

`release_gate.py`'s `check_quality_gates` has no rule at all for
`eval_score_delta` or `is_canary_tested` — both fields are silently
ignored, which is why release 2 got the same `NEEDS_APPROVAL` verdict as a
routine, safe app-layer fix, and release 6 sailed through `staging` as a
plain `ALLOW`. Answer, in a few sentences each:

1. Is it safe to leave `eval_score_delta` and `is_canary_tested`
   unclassified in a real release pipeline for `answer-svc`? Why or why
   not?
2. If you extended `check_quality_gates` (or added a new function
   alongside it) with a rule for these two fields, what would it actually
   check for — a fixed threshold, a direction-sensitive rule, an override
   condition for urgent safety fixes, or some combination? Justify your
   choice using release 4 as the hard case.
