# Rollout Solution: DevSecOps Policy Rollout for brightpay

This is a reference — full reasoning, not just a table. Real teams could
land on a slightly different specific top-3 list; what should match is the
*shape* of the reasoning: weight blast radius (payments/PII) and
demonstrated incident history together rather than either alone, roll out
the cheap, universally-applicable control (secrets) everywhere immediately
regardless of curation bandwidth, and staff triage capability ahead of
where blocking policy actually exists, not behind it.

## Part 1 — Ranking and the top 3

| Service | Payments/PII | Incidents (90d) | PR volume/wk | Priority rank | Why |
|---|---|---|---|---|---|
| api-gateway | No | 1 | 12 | 6 | High traffic but low incident count and no direct payments/PII exposure — a real candidate eventually, not urgent now. |
| auth-service | No (credentials, not payments) | 2 | 8 | 5 | Sensitive by nature (handles auth tokens) but doesn't move money or store PII directly; moderate incident count. |
| catalog-service | No | 1 | 10 | 8 | High PR volume but low criticality and low incident count — content data, not payments. |
| pricing-service | No | 0 | 5 | 10 | Lowest incident count, no payments exposure, lowest PR volume of any service on the list. Nothing in the data argues for prioritizing it. |
| inventory-service | No | 3 | 9 | 4 | No direct payments/PII, but the third-highest incident count on the list — a real signal something there keeps breaking, even if not security-flagged specifically. |
| **ledger-service** | **Yes** | 2 | **14 (highest)** | **2** | Handles payments directly, and has the highest PR volume of any remaining service — more code changing every week means more opportunities for a real vulnerability to slip in undetected without a tuned blocking gate. |
| **refunds-service** | **Yes** | **4 (highest)** | 6 | **1** | Handles payments AND has the highest incident count of any service in the dataset — the same combination (criticality + demonstrated incident history) that made `inventory-service` the top pick in the Week 10 observability project. This is the strongest signal in the whole table. |
| fraud-detection-service | Yes | 1 | 7 | 7 | Handles payments-adjacent, sensitive data, but the lowest incident count among the payments/PII-handling services — a real candidate for next quarter, but the data doesn't put it ahead of the three below. |
| admin-portal | No (but broad internal DB access) | 0 | 4 | 9 | No payments/PII exposure and zero recent incidents, but flagged in Part 4 below as a blind spot worth tracking regardless of not making the top 3 this quarter. |
| **partner-integrations-service** | **Yes** | 2 | 6 | **3** | Handles payments moving to *external* parties — a materially larger blast radius than an internal-only payments service, since a vulnerability here has consequences outside `brightpay`'s own systems entirely. |

**Top 3 for deep SAST/SCA curation this quarter: `refunds-service`,
`ledger-service`, `partner-integrations-service`.** All three handle
payments directly, and together they cover the two dimensions that
actually predict risk in this dataset: `refunds-service` wins on
demonstrated incident history, `ledger-service` wins on sheer PR
volume (more changing code, more surface area per week), and
`partner-integrations-service` wins on blast radius (money leaving the
company's own systems entirely). `fraud-detection-service` is a
legitimate near-miss — it's the honest trade-off this ranking makes,
not an oversight — and belongs at the top of next quarter's list.

## Part 2 — Secrets everywhere now; the other 7 stay advisory, deliberately

1. **Why secret scanning doesn't need shadow-run tuning:** SAST and SCA
   curation exist to solve a false-positive problem — a rule like
   "flag any `subprocess` call" needs measurement in a specific codebase
   to know whether it's mostly noise there. A secret-scanning match
   (a string matching a known API-key format, a private-key header, high
   entropy in a credential-shaped field) either is or isn't a real
   credential, largely independent of which codebase it's found in — the
   detection problem doesn't get meaningfully more or less accurate by
   waiting two weeks to observe one specific service's patterns. Combined
   with the fact that a leaked secret is exploitable the instant it
   exists, there's no version of "wait and tune" that makes sense here the
   way it does for SAST.
2. **Whether advisory-only for the other 7 is acceptable:** yes, as a
   deliberate interim state, and it's structurally different from
   `checkout-api`'s original mistake. `checkout-api` failed because a
   *full, uncurated ruleset ran in blocking mode* with no triage
   capacity behind it. Advisory-only for the other 7 means the same full
   ruleset runs and is fully visible — nothing is hidden — but nothing
   blocks a merge, so there's no merge-time pain to route around with
   suppression comments. It only recreates the `checkout-api` problem if
   it silently *becomes* blocking later (say, via a copy-pasted CI config
   from `refunds-service`) without the curation step happening first.

## Part 3 — Staff every team now, not just the top 3

1. **Every team gets a security champion this quarter, not just the top
   3.** Secret scanning goes out to all 10 services immediately and
   always blocks — meaning every one of those 10 teams needs someone
   equipped to handle a blocked PR and know what "resolved" actually
   means for a leaked credential (see Session 11.2) starting this
   quarter, regardless of whether their service's SAST/SCA policy has
   been tuned yet. Staffing champions only for the 3 curated services
   would leave 7 teams facing a brand-new, always-blocking check with
   zero first-line support — precisely the "pain shifted left, capability
   left behind" failure mode from Sub-topic 3, just applied to a
   different control.
2. **What every champion needs to know this quarter, regardless of
   curation status:** how to read a secret-scanning finding and start a
   rotation (not just delete the line and re-push — the credential is
   still compromised), how to distinguish a real secret from a
   false-positive-shaped string (a test fixture that intentionally looks
   like a key format but isn't live), and how to file a useful escalation
   to the central team. Champions on the 3 curated services additionally
   need training on the specific curated rule set and its known
   false-positive edge cases once curation finishes — but that's an
   addition to the baseline training, not a substitute for it.

## Part 4 — General rules

1. **Rank by criticality (payments/PII exposure) combined with
   demonstrated incident history, and use PR volume and blast radius as
   tiebreakers between similarly-critical services** — not any one signal
   alone. Incident history alone would have missed `ledger-service`'s
   sheer velocity and `partner-integrations-service`'s external blast
   radius; criticality alone (payments/PII) would have left `refunds-service`,
   `ledger-service`, and `partner-integrations-service` in an
   unbroken three-way tie with `fraud-detection-service`, with no way to
   choose among them without the tiebreaker signals.
2. **The mistake to avoid with the 7 leftover services is letting
   "advisory-only" quietly drift into "blocking" without ever running the
   curation process** — for example, a well-meaning engineer copying
   `refunds-service`'s CI config into `catalog-service` because it "looks
   like the right setup," without first shadow-running and measuring the
   false-positive rate for `catalog-service`'s own code. That's exactly
   how `checkout-api` ended up blocking on an unmeasured, uncurated
   ruleset in the first place — the specific mechanism doesn't require
   bad intent, just a shortcut around the measurement step.
3. **A staffing rule that survives scaling to 20 services**: security
   champions scale roughly linearly with engineering teams (one per team,
   ~10–20% of their time), while the central security team's role stays
   focused on curation and escalation handling — work that scales with
   the *number of policies actively being tuned or reviewed*, not with
   total service count. A central team of 3 curating 3 services a quarter
   scales the same way whether there are 10 services or 20 waiting in
   line; what has to scale with total service count is the champions
   layer, not the central team, which is exactly why staffing champions
   broadly (Part 3) matters more as the company grows, not less.
