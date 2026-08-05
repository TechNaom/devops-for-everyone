# Migration Worksheet: Vault Migration & Rotation Policy for infer-svc

Fill in every `___FILL_ME___` below with your own reasoning. Compare
against `migration-solution.md` once you've made a genuine attempt.

## Part 1 — Vault migration priority order

For each of the five services' LLM API key usage, and the other secrets
you know they hold, assign a migration priority (`P0` = migrate this
week, `P1` = migrate this quarter, `P2` = migrate eventually, no rush) and
justify it.

| Secret / service | Priority (P0/P1/P2) | Why |
|---|---|---|
| Shared `LLM_API_KEY` used by all five services | ___FILL_ME___ | ___FILL_ME___ |
| `infer-svc`'s database credential | ___FILL_ME___ | ___FILL_ME___ |
| `nightly-summarizer`'s and `dataset-labeler`'s batch-job credentials | ___FILL_ME___ | ___FILL_ME___ |
| `support-bot-service`'s customer-data database credential | ___FILL_ME___ | ___FILL_ME___ |

Answer directly, in a sentence or two each:

1. Which single change would have most directly prevented this specific
   incident from becoming a 40-minute SEV-1, even if nothing else about
   the secrets setup changed? Justify using the postmortem's actual
   timeline, not a general principle.
2. The postmortem describes a key that was valid, unrotated, and shared
   for six weeks before anyone noticed the leak. If a rotation cadence had
   existed — even an imperfect one — what specifically would have changed
   about this incident's severity, independent of the scoping fix?

## Part 2 — Scoping and rotation policy going forward

Define the policy a different engineer could implement from your answer
alone — "rotate keys regularly" is not specific enough.

| Secret type | Scoping approach | Rotation cadence | Trigger for emergency (out-of-cycle) rotation |
|---|---|---|---|
| LLM API keys (per-service) | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ |
| Database credentials | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ |
| Batch-job service credentials (nightly-summarizer, dataset-labeler) | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ |
| CI/CD publishing tokens | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ |

Answer directly:

1. Why should `infer-svc`, `recommendation-service`, and
   `support-bot-service` each get their own separate LLM API key instead
   of continuing to share one, given they're all calling the same
   provider for a similar purpose? What specifically would each service's
   own key have changed about this incident's 40-minute timeline?
2. The two batch jobs (`nightly-summarizer`, `dataset-labeler`) have no
   user-facing impact if briefly unavailable. Does that change how
   aggressively you'd rotate their credentials compared to
   `infer-svc`'s, or is "no user-facing impact" irrelevant to the
   rotation decision? Justify using the actual risk a leaked batch-job
   credential poses versus the actual cost of rotating it more often.

## Part 3 — What NOT to rush

List at least three things you are **deliberately** choosing not to
migrate first, not to rotate on a short cycle, or not to build right now,
and justify each using the real overhead trade-off — not "it didn't occur
to me," but "I considered it and it's not worth doing yet."

| Deliberately not prioritized | Why not, specifically |
|---|---|
| ___FILL_ME___ | ___FILL_ME___ |
| ___FILL_ME___ | ___FILL_ME___ |
| ___FILL_ME___ | ___FILL_ME___ |

Answer directly, in a few sentences:

1. A teammate proposes rotating every secret in the company, regardless of
   type or risk, on a fixed 15-minute cycle, arguing "shorter is always
   safer." Using this incident and the real operational cost of rotation
   (client integration work, and the risk that a broken rotation itself
   causes an outage), explain why that proposal is a mistake in the
   opposite direction from what caused this incident, not a stronger
   version of the correct fix.
2. Given five services and limited engineering time, would you migrate
   all five to per-service scoped keys simultaneously, or sequence them?
   If sequencing, what order, and why — use each service's actual traffic
   pattern and user-facing exposure from `scenario.md` to justify the
   order, not just "highest severity first" as an unexamined default.
