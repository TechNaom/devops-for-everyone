# Postmortem: infer-svc Leaked LLM API Key, 2026-07-21

**Status:** Resolved. **Severity:** SEV-1. **Duration of investigation:** 40 minutes (09:14 UTC leak detected — 09:54 UTC key fully revoked and all services confirmed on new credentials).

## Summary

At 09:14 UTC, an automated GitHub secret-scanning alert fired on a public
fork of `infer-svc`'s deployment tooling repo: a `.env` file containing
`LLM_API_KEY=sk-...` had been committed six weeks earlier and was now
visible in the fork's history. The key was a single, org-wide LLM provider
API key — the same key used by every service in the company that makes LLM
calls, including `infer-svc`, `recommendation-service`,
`support-bot-service`, and two internal batch jobs. It had never been
rotated since it was first issued fourteen months earlier. By the time the
key was fully revoked and every affected service was confirmed running on
a replacement, 40 minutes had passed.

## What we knew at 09:14, and what we didn't

The secret-scanning alert told us exactly what leaked (the key itself, in
plaintext, from the diff) and exactly when the exposure became public (the
fork's creation timestamp, six weeks prior). It did not tell us — and
nothing in our existing tooling could tell us — which services actually
depended on that specific key, whether any of them would break the moment
it was revoked, or how much LLM spend had already been billed to it in the
six weeks it had been silently exposed. See `leaked-secret-inventory.txt`
for the raw grep output the on-call engineer worked from while trying to
answer that first question.

## What actually took 40 minutes

1. **Minutes 0–14: figuring out what uses the key at all.** The key lived
   in a single shared `.env.production` template that every service's
   deploy pipeline copied from — there was no per-service record of "which
   services actually pulled this specific credential." The on-call
   engineer had to grep every service's deployment config and Slack's
   incident channel history for prior mentions of `LLM_API_KEY` to build a
   list of affected services, arriving at five: `infer-svc`,
   `recommendation-service`, `support-bot-service`, and two internal batch
   jobs (`nightly-summarizer`, `dataset-labeler`).
2. **Minutes 14–19: checking the provider's billing dashboard for anomalous
   spend.** Because the key was shared across five consumers, the billing
   dashboard's per-key spend figure was a single blended number — there
   was no way to tell whether the six-week exposure had actually been
   exploited by anyone outside the company without also knowing what
   *normal* combined spend across five services looked like, which nobody
   had a baseline for. The team could not answer "were we actually abused"
   with confidence — only "we can't rule it out."
3. **Minutes 19–30: revoking the key and issuing a replacement.** Revoking
   at the provider dashboard took under a minute. The consequence was that
   all five services immediately started failing every LLM call, since none
   of them had a fallback or a way to pick up a new key without a redeploy
   — the key had been baked into each service's environment at deploy
   time, not fetched live from anywhere. A new key was issued within a
   few minutes of revocation.
4. **Minutes 30–40: redeploying all five affected services with the new
   key.** Each service required its own deploy pipeline run, in sequence,
   because the team wanted to verify each one recovered before moving to
   the next given the SEV-1 severity. `infer-svc` and
   `recommendation-service` recovered within a couple of minutes each;
   the two batch jobs, which only ran on a schedule, weren't confirmed
   healthy until their next scheduled run each picked up the new
   environment configuration.

Total time from detection to full recovery: 40 minutes, with LLM-serving
functionality degraded or unavailable for roughly 20 of those minutes
across the five affected services.

## Contributing factors

- **One shared, unscoped key across five unrelated services.** There was
  no way to revoke access for the one service whose repo actually leaked
  it without also breaking the other four, and no way to know in advance
  which services depended on it without manual investigation.
- **No rotation history at all.** The key had never been rotated once in
  fourteen months. A rotation cadence — even an imperfect one — would have
  meant the exposed key was likely already invalid by the time the fork
  was discovered, rather than being valid, unrotated, and shared for six
  full weeks of undetected exposure.
- **No usage or spend attribution per service.** Because five services
  shared one key, nobody could answer "how much of our LLM spend is
  `infer-svc` specifically responsible for" even under normal operation,
  let alone during a possible-abuse window — the same blended-metric
  problem Week 10's `answer-svc` postmortem hit with error rates, here
  applied to cost.
- **Credentials baked into deploy-time environment, not fetched live.**
  Every affected service needed a full redeploy to pick up the new key,
  because none of them re-fetched credentials at runtime from a central
  source — the same "coordination problem grows with every copy" failure
  mode this session's lesson describes.

## Follow-up action (this is the task)

`infer-svc` and its four sibling services need a real vault migration plan
— which secrets move first, how they should be scoped going forward, what
rotation cadence makes sense for each type of secret, and an honest
accounting of what does *not* need aggressive rotation given the real
operational overhead involved. That design work is this project.
