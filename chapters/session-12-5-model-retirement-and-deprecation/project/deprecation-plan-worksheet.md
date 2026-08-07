# Deprecation Plan Worksheet: vertex-analytics

Fill in every `___FILL_ME___` below with your own reasoning. Compare
against `deprecation-plan-solution.md` once you've made a genuine
attempt.

## Part 1 — Rank the 6 superseded models and pick the top 3 to retire this year

Using `model-portfolio-baseline.json`, rank all 6 superseded (`v1`)
models and pick the **top 3** for retirement this year.

| Model | Criticality | Audit completed? | Audited consumers | Migration soak (months) | Your priority rank | Why |
|---|---|---|---|---|---|---|
| churn-predictor-v1 | low | ___FILL_ME___ | ___FILL_ME___ | 8 | ___FILL_ME___ | ___FILL_ME___ |
| fraud-scoring-v1 | high | ___FILL_ME___ | ___FILL_ME___ | 3 | ___FILL_ME___ | ___FILL_ME___ |
| email-subject-optimizer-v1 | low | ___FILL_ME___ | ___FILL_ME___ | 20 | ___FILL_ME___ | ___FILL_ME___ |
| warehouse-routing-v1 | high | ___FILL_ME___ | ___FILL_ME___ | 14 | ___FILL_ME___ | ___FILL_ME___ |
| sentiment-tagger-v1 | low | ___FILL_ME___ | ___FILL_ME___ | 18 | ___FILL_ME___ | ___FILL_ME___ |
| credit-risk-scoring-v1 | high | ___FILL_ME___ | ___FILL_ME___ | 6 | ___FILL_ME___ | ___FILL_ME___ |

**Top 3 to retire this year, in order:** ___FILL_ME___

## Part 2 — What disqualifies the other 3 this year?

For each of the 3 models NOT in your top 3, name the *specific* blocker —
not just "it's riskier" — that has to be resolved before it can go on
next year's list:

1. ___FILL_ME___: ___FILL_ME___
2. ___FILL_ME___: ___FILL_ME___
3. ___FILL_ME___: ___FILL_ME___

## Part 3 — The notice-period and dependency-audit process, before any date gets announced

1. **Minimum notice period.** Using this chapter's Sub-topic 4 reasoning,
   what's the minimum deprecation notice period you'd set, and through
   what channel would you announce it so it isn't a repeat of
   `pricing-model-v2`'s Slack-only announcement? ___FILL_ME___
2. **Dependency audit timing.** Should the dependency audit run before
   or after a sunset date is announced to the rest of the company? Justify
   using what actually went wrong with `pricing-model-v2`:
   ___FILL_ME___
3. **What happens to a model whose audit is not yet complete** (like
   `fraud-scoring-v1` or `warehouse-routing-v1`) if leadership pushes to
   retire it anyway this year? ___FILL_ME___

## Part 4 — Verified decommission and data retention

1. **What does "decommission verified" actually require checking**,
   beyond "we stopped actively developing it"? Be specific about what
   the platform team failed to check with `pricing-model-v2`:
   ___FILL_ME___
2. **`credit-risk-scoring-v1`'s note mentions a compliance archival job
   with a 7-year regulatory retention requirement on the model's scoring
   logs.** Does retiring the model's serving endpoint mean deleting its
   artifacts, training data, and logs on the same timeline? Why or why
   not, and what does this imply about writing a data retention/deletion
   policy as a separate step from the decommission itself?
   ___FILL_ME___

## Part 5 — General rules, not just this year's list

1. **A rule for deciding which models are safe to retire**, that would
   generalize past this specific portfolio of 6 — should criticality,
   audit completeness, or migration soak time dominate the ranking, or
   should a model be disqualified outright if any one of them fails a
   minimum bar, regardless of how well it scores on the others?
   ___FILL_ME___
2. **A rule for what "safe to retire" does NOT mean**, based on the
   `pricing-model-v2` story — what's the one assumption that would be
   easiest to quietly make again with next year's batch of candidates if
   nobody is careful? ___FILL_ME___
