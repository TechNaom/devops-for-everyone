# Rollout Worksheet: DevSecOps Policy Rollout for brightpay

Fill in every `___FILL_ME___` below with your own reasoning. Compare
against `rollout-solution.md` once you've made a genuine attempt.

## Part 1 — Which 3 of the 10 remaining services get deep SAST/SCA curation first?

Using `service-security-baseline.json` (PR volume, baseline finding count,
whether the service handles payments/PII, incident history), rank all 10
services and pick the **top 3** for deep curation this quarter.

| Service | Handles payments/PII | Incidents (90d) | PR volume/wk | Your priority rank | Why |
|---|---|---|---|---|---|
| api-gateway | ___FILL_ME___ | 1 | 12 | ___FILL_ME___ | ___FILL_ME___ |
| auth-service | ___FILL_ME___ | 2 | 8 | ___FILL_ME___ | ___FILL_ME___ |
| catalog-service | ___FILL_ME___ | 1 | 10 | ___FILL_ME___ | ___FILL_ME___ |
| pricing-service | ___FILL_ME___ | 0 | 5 | ___FILL_ME___ | ___FILL_ME___ |
| inventory-service | ___FILL_ME___ | 3 | 9 | ___FILL_ME___ | ___FILL_ME___ |
| ledger-service | ___FILL_ME___ | 2 | 14 | ___FILL_ME___ | ___FILL_ME___ |
| refunds-service | ___FILL_ME___ | 4 | 6 | ___FILL_ME___ | ___FILL_ME___ |
| fraud-detection-service | ___FILL_ME___ | 1 | 7 | ___FILL_ME___ | ___FILL_ME___ |
| admin-portal | ___FILL_ME___ | 0 | 4 | ___FILL_ME___ | ___FILL_ME___ |
| partner-integrations-service | ___FILL_ME___ | 2 | 6 | ___FILL_ME___ | ___FILL_ME___ |

(Fill in "Handles payments/PII" yourself from `service-security-baseline.json`.)

## Part 2 — What happens to secret scanning and to the other 7 services?

1. **Secret scanning rollout:** the scenario says always-block secret
   scanning can go out to all 10 services immediately, with no per-service
   tuning needed. Explain, using this chapter's Sub-topic 4 reasoning,
   *why* secret scanning specifically doesn't need the same shadow-run and
   false-positive tuning process that SAST/SCA curation requires:
   ___FILL_ME___
2. **The other 7 services** (not in your top 3) stay on advisory-only
   SAST/SCA scanning this quarter — visible findings, nothing blocks.
   Is that acceptable as an interim state, or does it recreate part of the
   `checkout-api` problem? Justify: ___FILL_ME___

## Part 3 — Staffing the security champions program

`brightpay` has 10 engineering teams (one per remaining service) and a
3-person central security team.

1. **Should every team get a security champion this quarter, or only the
   3 teams whose services are getting deep curation?** Justify using what
   secret scanning's company-wide, immediate rollout implies about who
   needs to be equipped to triage findings starting now, not just once
   their service's SAST/SCA policy is tuned: ___FILL_ME___
2. **What does a security champion actually need to be trained on, given
   that most teams will initially only be dealing with secret-scanning
   findings and advisory-only SAST/SCA noise, not a fully tuned blocking
   policy?** ___FILL_ME___

## Part 4 — General rules, not just this rollout

1. **A rule for deciding which services get deep curation first**, that
   would generalize past this specific list of 10 — should it weight
   "handles payments/PII" more heavily than incident history, or the
   reverse, or combine them, and how? ___FILL_ME___
2. **A rule for what NOT to do with the 7 services that don't make the
   cut this quarter** — what's the one mistake, based on the
   `checkout-api` story, that would be easiest to repeat with those 7 if
   nobody is careful? ___FILL_ME___
3. **A staffing rule for the security champions program** that would
   still make sense if `brightpay` doubled to 20 services next year
   without doubling the central security team: ___FILL_ME___
