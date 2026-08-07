# Fine-Tuning Pipeline Worksheet: ferrovia's Full Portfolio

Fill in every `___FILL_ME___` below with your own reasoning. Compare
against `finetune-pipeline-solution.md` once you've made a genuine attempt.

## Part 1 — Which models need a critical-aware gate, and which don't?

Using `finetune-portfolio-baseline.json` (critical subcategories, release
cadence, current gate maturity, production traffic share), classify every
model.

| Model | Critical subcategories? | Current gate maturity | Needs critical-aware gate? | Why |
|---|---|---|---|---|
| content-moderation-model | self-harm-adjacent, csam-adjacent | aggregate-only | ___FILL_ME___ | ___FILL_ME___ |
| fraud-risk-scorer | high-value-fraud, account-takeover | none | ___FILL_ME___ | ___FILL_ME___ |
| support-ticket-router | legal-compliance-escalation | aggregate-only | ___FILL_ME___ | ___FILL_ME___ |
| spam-filter-model | none | aggregate-only | ___FILL_ME___ | ___FILL_ME___ |
| recommendation-ranker | none | aggregate-only | ___FILL_ME___ | ___FILL_ME___ |
| churn-prediction-model | none | none | ___FILL_ME___ | ___FILL_ME___ |
| internal-code-review-assistant | none | none | ___FILL_ME___ | ___FILL_ME___ |

## Part 2 — Canary rollout policy per model

For each model that gets a critical-aware gate (Part 1), design a canary
rollout policy: what percentage of traffic does a newly-promoted candidate
see first, and for how long, before it gets 100% of traffic?

1. **content-moderation-model** (release cadence: 4/month, traffic share: high) &mdash; canary %: ___FILL_ME___, duration: ___FILL_ME___, reasoning: ___FILL_ME___
2. **fraud-risk-scorer** (release cadence: 2/month, traffic share: high) &mdash; canary %: ___FILL_ME___, duration: ___FILL_ME___, reasoning: ___FILL_ME___
3. **support-ticket-router** (release cadence: 3/month, traffic share: medium) &mdash; canary %: ___FILL_ME___, duration: ___FILL_ME___, reasoning: ___FILL_ME___
4. What should happen for the models that DON'T get a critical-aware gate (spam-filter-model, recommendation-ranker, churn-prediction-model, internal-code-review-assistant) &mdash; do they still need a canary step, even with a simpler aggregate-only gate behind them? Justify: ___FILL_ME___

## Part 3 — The rollback runbook

1. **What has to be true at promotion time, for every model regardless of
   gate maturity, for a future rollback to take minutes instead of days?**
   Use Session 12.1's registry discipline and ferrovia's actual 11-minute
   rollback as your reference point: ___FILL_ME___
2. **Write the runbook as a short, numbered sequence of steps** a platform
   engineer should be able to follow under pressure, for any model in the
   portfolio, without needing model-specific knowledge memorized in
   advance: ___FILL_ME___
3. **What's the one thing that would make ferrovia's actual 9-day detection
   delay happen again, even with a correct gate and a fast rollback path
   both in place?** (Hint: the gate and the rollback both operate at
   promotion time and after a human decides to act &mdash; what's still
   missing in between?) ___FILL_ME___

## Part 4 — General rules, not just this portfolio

1. **A rule for deciding which models need a critical-aware gate**, that
   would generalize past this specific list of 7 &mdash; what's the actual
   test, and is "handles something high-stakes" enough on its own, or does
   it need a second condition too? ___FILL_ME___
2. **A rule for how canary duration should scale with release cadence** &mdash;
   should a model promoted 8 times a month get the same canary duration as
   one promoted twice a month, or does something have to give? ___FILL_ME___
3. **A staffing/ownership rule for the 4-person central ML platform team**,
   so they don't become the same bottleneck Session 11.1's brightpay
   security team became, if `ferrovia`'s portfolio grows from 7 models to
   20: ___FILL_ME___
