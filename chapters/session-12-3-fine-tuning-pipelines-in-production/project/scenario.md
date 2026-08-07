# Scenario: The Fine-Tuning Release Pipeline for ferrovia's Full Portfolio

`ferrovia` is the content-moderation company from this session's lesson.
After the `v14` incident &mdash; an aggregate score that looked like a clean
win while self-harm-adjacent recall silently collapsed from 88% to 61%,
undetected for 9 days &mdash; the ML platform team fixed
`content-moderation-model`'s gate: critical-category regressions are now
checked before the aggregate, with a tight tolerance, exactly as this
session's lesson describes. `content-moderation-model` is mid-upgrade to
that policy.

Leadership wants the same discipline applied everywhere. `ferrovia` fine-tunes
**7 models across 5 teams** (see `finetune-portfolio-baseline.json`), most of
which still have no critical-aware gate at all &mdash; either an aggregate-only
check or no automated gate whatsoever. **Your job is to design the release
pipeline policy for the whole portfolio.**

## What actually varies across the portfolio

- **Not every model has a critical subcategory.** `fraud-risk-scorer` and
  `support-ticket-router` clearly do (missing a high-value fraud case or a
  legal-compliance escalation causes real, disproportionate harm even at low
  volume, the same shape as self-harm-adjacent content). `spam-filter-model`,
  `recommendation-ranker`, `churn-prediction-model`, and
  `internal-code-review-assistant` don't have an equivalent high-stakes,
  low-volume slice &mdash; a regression on any of their subcategories is
  either evenly distributed risk or genuinely low-stakes. Building a
  critical-category gate for a model that has no critical subcategory is
  pure overhead with no corresponding safety benefit.
- **Release cadence varies a lot** &mdash; from `recommendation-ranker`
  retraining 8 times a month to `fraud-risk-scorer` and `churn-prediction-model`
  retraining only twice a month. A canary rollout policy that makes sense for
  a model promoted twice a month (longer canary window, more scrutiny per
  promotion) may not make sense unchanged for one promoted eight times a
  month (canary time adds up fast at that cadence).
- **Production traffic share and blast radius vary** &mdash;
  `internal-code-review-assistant` has no external users at all;
  `content-moderation-model`, `fraud-risk-scorer`, `spam-filter-model`, and
  `recommendation-ranker` are all high-traffic, user-facing systems where a
  bad promotion reaches a lot of people fast.
- **Gate maturity today is inconsistent** &mdash; some models already have
  an aggregate-only gate (a real, if incomplete, foundation to build on);
  two have no automated gate at all.

## What the Core exercise doesn't cover

The Core exercise's `finetune_gate.py` assumes a policy already exists (per-category
tolerances, a critical flag) and decides one candidate's promotion against
it for one model. This project is the step before that: deciding **which
models in a real portfolio actually need a critical-aware gate** (not every
model does), **what canary rollout policy fits each model's release cadence
and blast radius**, and **what a rollback runbook looks like when it has to
work for the whole portfolio, not just one incident's specific circumstances.**

## Core path vs. Pro path in this session

The Core-path takeaway: given a gate policy with a critical-category
tolerance, `decide_promotion` correctly refuses to promote a candidate that
regresses on a critical category, no matter how good its aggregate looks.
The Pro-path judgment: deciding *which models in a 7-model, 5-team portfolio
actually need that machinery*, designing a canary policy that scales with
each model's own release cadence and blast radius (bridging to Session 8.5),
and writing a rollback runbook the whole platform team can execute under
pressure &mdash; not just for `content-moderation-model`, but for whichever
model has the next incident &mdash; has no single script that answers it. It
requires reading the portfolio data for risk signals, weighing them against
each other, and making a real, portfolio-wide policy decision in writing.
